import json
import os
from collections import Counter
from datetime import datetime
from pathlib import Path
from unittest.mock import Mock
from uuid import uuid4

import psycopg
import pytest
from psycopg import sql
from psycopg.conninfo import make_conninfo
from pydantic import ValidationError
from rich.text import Text
from typer.testing import CliRunner

from backend.app.cli import app
from backend.app.config import Settings
from backend.app.db.connection import create_pool
from backend.app.db.schema import init_db
from backend.app.embeddings.provider import EmbeddingProvider, HashEmbeddingProvider
from backend.app.generation.llm import LLMProvider
from backend.app.generation.rag import Citation, RAGService, detect_query_language
from backend.app.ingestion.parsers import extract_identifiers, parse_document
from backend.app.ingestion.pipeline import ingest_directory
from backend.app.retrieval.engine import (
    RetrievalEngine,
    RetrievalMode,
    RetrievedChunk,
    extract_query_codes,
)
from eval.runner import (
    CATEGORIES,
    EvaluationQuestion,
    EvaluationSplit,
    _cited_clauses,
    _score_question,
    abstention_accuracy,
    citation_accuracy,
    contains_fact,
    fact_citations,
    hit_at_k,
    load_dataset,
    percentile,
    reciprocal_rank,
    run_evaluation,
)

CORPUS = Path(__file__).resolve().parents[1] / "data" / "documents"
PART_ID_DATASET = Path(__file__).resolve().parents[1] / "eval" / "dataset-part-id-gate.json"


def _verbatim(text):
    return " ".join(text.casefold().split())


def test_part_id_benchmark_covers_partial_matches_and_uses_verified_facts():
    questions = load_dataset(PART_ID_DATASET)
    assert len(questions) == len({question.query for question in questions}) == 16
    assert Counter((question.answerable, question.language) for question in questions) == {
        (answerable, language): 4
        for answerable in (True, False)
        for language in ("en", "tr")
    }
    documents = {
        path.name: parse_document(path) for path in CORPUS.iterdir() if path.is_file()
    }
    known = {code for doc in documents.values() for code in doc.product_codes}
    partial = Counter()
    for question in questions:
        products = set(extract_identifiers(question.query)[0])
        assert products, question.id
        if not question.answerable:
            if products & known and products - known:
                partial[question.language] += 1
            continue
        doc = documents[question.expected_doc]
        assert products.issubset(doc.product_codes), question.id
        location = [
            segment.text
            for segment in doc.segments
            if segment.page_number == question.expected_page
            and all(
                _verbatim(key) in _verbatim(segment.section_title or "")
                for key in question.expected_section_keywords
            )
        ]
        for fact in question.expected_facts:
            assert any(contains_fact(text, fact) for text in location), (question.id, fact)
    assert partial == {"en": 2, "tr": 2}


def test_dataset_is_balanced_and_every_fact_matches_the_verified_source_location():
    questions = load_dataset()
    assert len(questions) == len({question.query for question in questions}) == 32
    assert Counter(
        (question.category, question.language) for question in questions
    ) == {
        (category, language): 4 for category in CATEGORIES for language in ("tr", "en")
    }
    documents = {
        path.name: parse_document(path) for path in CORPUS.iterdir() if path.is_file()
    }
    document_codes = {
        code for doc in documents.values() for code in doc.product_codes + doc.standards
    }
    assert {
        question.expected_doc for question in questions if question.answerable
    } == set(documents)
    unknown, known = set(), set()
    for question in questions:
        codes = set(extract_query_codes(question.query))
        assert detect_query_language(question.query) == question.language, question.id
        if not question.answerable:
            assert question.expected_doc is None and not question.expected_facts
            known.update(codes & document_codes)
            unknown.update(codes - document_codes)
            continue
        doc = documents[question.expected_doc]
        if question.category == "exact_code_standard":
            assert codes & set(doc.product_codes + doc.standards), question.id
        if question.category == "semantic_paraphrase":
            assert not codes, question.id
        if question.category == "cross_lingual":
            assert doc.language != question.language, question.id
        if doc.file_format == "pdf":
            assert 1 <= question.expected_page <= doc.page_count, question.id
        matching = [
            segment
            for segment in doc.segments
            if segment.page_number == question.expected_page
            and all(
                _verbatim(key) in _verbatim(segment.section_title or "")
                for key in question.expected_section_keywords
            )
        ]
        assert matching, question.id
        for fact in question.expected_facts:
            assert any(
                _verbatim(fact) in _verbatim(segment.text) for segment in matching
            ), (question.id, fact)
    assert unknown == {"HV-900", "TI-6AL-4V", "ISO 14001", "PEEK-CF30"}
    assert known == {"EPX-420", "AL-6061-T6"}
    text = _verbatim(
        " ".join(segment.text for doc in documents.values() for segment in doc.segments)
    )
    assert not any(
        term in text
        for term in ("satış fiyatı", "garanti", "lead time", "minimum order")
    )


def test_dataset_schema_rejects_source_without_pdf_page_and_duplicate_ids(tmp_path):
    dataset = load_dataset()
    record = next(
        item for item in dataset if item.expected_page is not None
    ).model_dump()
    with pytest.raises(ValidationError, match="PDF sources require a page"):
        EvaluationQuestion.model_validate(record | {"expected_page": None})
    path = tmp_path / "duplicates.json"
    path.write_text(json.dumps([record, record]), encoding="utf-8")
    with pytest.raises(ValueError, match="IDs must be unique"):
        load_dataset(path)


def test_hard_split_is_balanced_and_has_plausible_same_identifier_distractors():
    questions = load_dataset(CORPUS.parents[1] / "eval" / "dataset-hard.json")
    smoke = load_dataset()
    assert len(questions) == len({question.query for question in questions}) == 16
    assert not {question.id for question in smoke} & {question.id for question in questions}
    assert not {question.query for question in smoke} & {question.query for question in questions}
    assert Counter(
        (question.category, question.language) for question in questions
    ) == {
        (category, language): 2 for category in CATEGORIES for language in ("tr", "en")
    }
    documents = {
        path.name: parse_document(path) for path in (CORPUS / "hard").glob("*.md")
    }
    assert {question.expected_doc for question in questions if question.answerable} == set(documents)
    for question in questions:
        codes = set(extract_query_codes(question.query))
        assert detect_query_language(question.query) == question.language, question.id
        if not question.answerable:
            assert codes
            assert sum(codes <= set(doc.product_codes) for doc in documents.values()) == 2
            continue
        source = documents[question.expected_doc]
        if question.category == "semantic_paraphrase":
            assert not codes
        else:
            assert codes and codes <= set(source.product_codes)
        (distractor,) = [
            doc for doc in documents.values()
            if doc != source and set(source.product_codes) & set(doc.product_codes)
        ]
        if question.category == "cross_lingual":
            assert distractor.language == question.language != source.language
        locations = [
            segment for segment in source.segments
            if all(
                _verbatim(key) in _verbatim(segment.section_title or "")
                for key in question.expected_section_keywords
            )
        ]
        assert locations
        for fact in question.expected_facts:
            assert any(contains_fact(segment.text, fact) for segment in locations), question.id
            assert not any(
                contains_fact(segment.text, fact) for segment in distractor.segments
            ), question.id


def test_retrieval_and_abstention_metrics_use_correct_ranks_and_denominators():
    ranking = ["wrong.pdf", "wrong.pdf", "correct.pdf", "fourth.pdf"]
    assert [hit_at_k(ranking, "correct.pdf", k) for k in (1, 3, 5)] == [0, 1, 1]
    assert reciprocal_rank(ranking, "correct.pdf") == pytest.approx(1 / 3)
    assert reciprocal_rank(ranking, "missing.pdf") == 0
    assert abstention_accuracy(
        [True, False, True], [True, False, False]
    ) == pytest.approx(2 / 3)
    assert abstention_accuracy([], []) is None
    with pytest.raises(ValueError, match="equal length"):
        abstention_accuracy([True], [])


def test_citation_accuracy_checks_filename_and_appropriate_page_or_section():
    questions = {item.id: item for item in load_dataset()}
    pdf = questions["exact-en-01"]
    docx = questions["exact-tr-03"]
    correct = Citation(
        index=1,
        chunk_id=1,
        filename=pdf.expected_doc,
        page_number=2,
        section_title="Thermal and mechanical properties",
        snippet="28.5 MPa",
        score=0.5,
    )
    wrong_page = correct.model_copy(update={"page_number": 1})
    wrong_doc = correct.model_copy(update={"filename": "Other.pdf"})
    assert citation_accuracy(pdf, [correct, wrong_page, wrong_doc]) == pytest.approx(
        1 / 3
    )
    section = correct.model_copy(
        update={
            "filename": docx.expected_doc,
            "page_number": None,
            "section_title": "2. Numune alma ve kabul",
        }
    )
    assert citation_accuracy(docx, [section, correct]) == 0.5
    assert citation_accuracy(docx, []) == 0


@pytest.mark.parametrize(
    ("text", "expected", "matched"),
    [
        ("28,5 MPa [1]", "28.5 MPa", True),
        ("The limit is −40°C – +180°C.", "-40 °C – +180 °C", True),
        ("Use %12", "12%", True),
        ("5,000 cycles", "5000 cycles", True),
        ("Maksimum nem < %0,20", "< %0.20", True),
        ("Maksimum nem > %0,20", "< %0.20", False),
        ("185 MPa", "5 MPa", False),
        ("0.5 MPa", "5 MPa", False),
        ("-40 °C", "40 °C", False),
    ],
)
def test_fact_matching_preserves_values_and_normalizes_locale_variants(
    text, expected, matched
):
    assert contains_fact(text, expected) is matched


def test_percentiles_interpolate_in_unsorted_input_and_retain_null_for_no_samples():
    samples = [20.0, 5.0, 10.0, 15.0]
    assert percentile(samples, 0.5) == 12.5
    assert percentile(samples, 0.95) == pytest.approx(19.25)
    assert percentile([12], 0.95) == 12
    assert percentile([], 0.5) is None
    with pytest.raises(ValueError, match="quantile"):
        percentile(samples, 5)


def _mock_chunk(question, segment, chunk_id):
    return RetrievedChunk(
        chunk_id=chunk_id,
        document_id=1,
        filename=question.expected_doc,
        title="Fixture",
        doc_type="tds",
        language=question.language,
        page_number=segment.page_number,
        section_title=segment.section_title,
        content=segment.text,
        contextual_text=segment.text,
        score=0.8,
        vector_score=0.8,
        keyword_score=0.8,
    )


@pytest.mark.parametrize(
    ("answer", "expected", "cited", "supporting"),
    [
        ("The value is 28,5 MPa. [2] [1]", "supported", [2, 1], [1]),
        ("[2] [1] The value is 28.5 MPa.", "supported", [2, 1], [1]),
        ("Previous claim.\n  [1] The value is 28.5 MPa.", "supported", [1], [1]),
        ("[1] The material is epoxy. The value is 28.5 MPa.", "unsupported", [], []),
        ("[1]\nThe value is 28.5 MPa.", "unsupported", [], []),
        ("The value is 28.5 MPa [2].", "unsupported", [2], []),
        ("The value is 28.5 MPa [3].", "unsupported", [3], []),
        ("The value is 28.5 MPa [99].", "unsupported", [99], []),
        ("The value is 28.5 MPa. The material is epoxy [1].", "unsupported", [], []),
        ("The value is 28.5 MPa; the material is epoxy [1].", "unsupported", [], []),
        ("The value is 28.5 MPa.\n[1]", "unsupported", [], []),
        ("The value is 128.5 MPa [1].", "not_found", [], []),
    ],
)
def test_fact_citations_require_local_markers_and_fact_in_correct_full_chunk(
    answer, expected, cited, supporting
):
    question = next(item for item in load_dataset() if item.id == "exact-en-01")
    doc = parse_document(CORPUS / question.expected_doc)
    segment = next(item for item in doc.segments if contains_fact(item.text, "28.5 MPa"))
    chunk = _mock_chunk(question, segment, 1).model_copy(
        update={"content": "Background information. " * 30 + segment.text}
    )
    same_page_without_fact = chunk.model_copy(
        update={"chunk_id": 2, "content": "The value is 28.6 MPa."}
    )
    wrong_page_with_fact = chunk.model_copy(update={"chunk_id": 3, "page_number": 1})
    retriever = Mock(spec=RetrievalEngine)
    retriever.search.return_value = [chunk, same_page_without_fact, wrong_page_with_fact]
    llm = Mock(spec=LLMProvider)
    llm.generate.return_value = answer
    result = RAGService(retriever, llm).query("What is the lap shear strength?")
    if cited == [2]:
        assert citation_accuracy(question, result.citations) == 1
        assert result.citation_verified
    if supporting:
        assert not contains_fact(result.citations[-1].snippet, "28.5 MPa")
    assert fact_citations(question, result) == [
        {
            "fact": "28.5 MPa",
            "status": expected,
            "cited_indices": cited,
            "supporting_indices": supporting,
        }
    ]


@pytest.mark.parametrize(
    ("answer", "claim"),
    [
        ("+300 °C (maks. 2 saat) [2]", "+300 °C (maks. 2 saat)"),
        ("+300 °C (max. 2 hours) [2]", "+300 °C (max. 2 hours)"),
        ("+300 °C (min. 2 hours) [2]", "+300 °C (min. 2 hours)"),
        ("+300 °C (maks. 2 saat [2])", "+300 °C (maks. 2 saat"),
        ("+300 °C, maks. 2 saat [2]", "+300 °C, maks. 2 saat"),
        ("Unrelated claim. Temperature is +300 °C [2]", " Temperature is +300 °C"),
    ],
)
def test_abbreviations_do_not_break_cited_numeric_qualifiers(answer, claim):
    assert _cited_clauses(answer) == [(claim, [2])]


def test_sentence_ending_in_abbreviation_does_not_inherit_next_numeric_claim_citation():
    claims = _cited_clauses("+300 °C is the max. 2 hours is the hold time [2].")
    assert claims == [(" 2 hours is the hold time", [2])]


def test_fact_citations_do_not_share_markers_across_distinct_claims():
    question = next(item for item in load_dataset() if item.id == "cross-tr-01")
    fact, *remaining = question.expected_facts
    alias = question.fact_aliases[fact][0]
    doc = parse_document(CORPUS / question.expected_doc)
    segment = next(item for item in doc.segments if contains_fact(item.text, fact))
    chunk = _mock_chunk(question, segment, 1).model_copy(update={"content": fact})
    second = chunk.model_copy(
        update={"chunk_id": 2, "content": " ".join(remaining)}
    )
    retriever = Mock(spec=RetrievalEngine)
    retriever.search.return_value = [chunk, second]
    llm = Mock(spec=LLMProvider)
    llm.generate.return_value = f"{alias} [2]. {' '.join(remaining)} [1]."
    result = RAGService(retriever, llm).query("Teknik değerler nelerdir?")
    facts = fact_citations(question, result)
    assert [item["status"] for item in facts] == ["unsupported"] * len(facts)
    assert [item["cited_indices"] for item in facts] == [[2], *([[1]] * len(remaining))]
    llm.generate.return_value = f"{alias} [1]. {' '.join(remaining)} [2]."
    result = RAGService(retriever, llm).query("Teknik değerler nelerdir?")
    assert [item["status"] for item in fact_citations(question, result)] == [
        "supported"
    ] * len(facts)
    llm.generate.return_value = f"{alias} [1]."
    result = RAGService(retriever, llm).query("Teknik değerler nelerdir?")
    scores = _score_question(question, result, with_llm=True)["scores"]
    assert scores["claim_citation_support"] == 1
    assert scores["supported_fact_recall"] == 1 / len(facts)
    llm.generate.return_value = "INSUFFICIENT_EVIDENCE: Belirtilmemiş."
    result = RAGService(retriever, llm).query("Teknik değerler nelerdir?")
    scores = _score_question(question, result, with_llm=True)["scores"]
    assert scores["claim_citation_support"] is None
    assert scores["supported_fact_recall"] == 0


@pytest.mark.parametrize("with_llm", [False, True])
def test_runner_scores_all_cases_and_writes_reports_with_mocked_generation(
    tmp_path, with_llm
):
    dataset = load_dataset()
    by_query = {item.query: item for item in dataset}
    documents = {
        path.name: parse_document(path) for path in CORPUS.iterdir() if path.is_file()
    }
    retriever = Mock(spec=RetrievalEngine)
    llm = Mock(spec=LLMProvider)

    def search(query, mode, top_k, filters):
        assert top_k == 5 and filters is None
        question = by_query[query]
        if not question.answerable:
            return []
        doc = documents[question.expected_doc]
        segment = next(
            item
            for item in doc.segments
            if item.page_number == question.expected_page
            and all(
                _verbatim(key) in _verbatim(item.section_title or "")
                for key in question.expected_section_keywords
            )
        )
        distractor = _mock_chunk(question, segment, 2).model_copy(
            update={"filename": "distractor.pdf"}
        )
        correct = _mock_chunk(question, segment, 1).model_copy(
            update={
                "content": "\n".join(question.expected_facts),
                "product_codes": doc.product_codes,
                "standards": doc.standards,
            }
        )
        ranked = (
            [distractor, correct]
            if mode == RetrievalMode.VECTOR
            else [correct, distractor]
        )
        products = set(extract_identifiers(query)[0])
        if products and not products.issubset(extract_identifiers(segment.text)[0]):
            identifier_segment = next(
                item for item in doc.segments
                if products.issubset(extract_identifiers(item.text)[0])
            )
            ranked.append(_mock_chunk(question, identifier_segment, 3))
        return ranked

    def generate(_, prompt):
        question = by_query[prompt.rpartition("\n\nQuestion: ")[2]]
        return (
            " ".join(
                question.fact_aliases.get(fact, [fact])[0]
                for fact in question.expected_facts
            )
            + " [1]"
        )

    retriever.search.side_effect = search
    llm.generate.side_effect = generate
    data = run_evaluation(
        RAGService(retriever, llm), output_dir=tmp_path, with_llm=with_llm
    )
    assert data["available"] is True
    assert data["metadata"]["split"] == "smoke"
    assert data["metadata"]["with_llm"] is with_llm
    assert (
        datetime.fromisoformat(data["metadata"]["timestamp"])
        .utcoffset()
        .total_seconds()
        == 0
    )
    assert len(data["metadata"]["dataset_sha256"]) == 64
    assert retriever.search.call_count == 96
    assert llm.generate.call_count == (72 if with_llm else 0)
    for mode, scores in data["summary"].items():
        assert scores["hit_at_1"] == (0 if mode == "vector" else 1)
        assert scores["mrr"] == (0.5 if mode == "vector" else 1)
        assert (
            scores["hit_at_3"] == scores["hit_at_5"] == scores["location_hit_at_3"] == 1
        )
        assert scores["chunk_fact_recall_at_3"] == scores["abstention_accuracy"] == 1
        assert (
            scores["false_refusal_rate"] == 0
            and scores["unanswerable_refusal_rate"] == 1
        )
        assert (
            scores["retrieval_latency_ms"]["n"] == len(data["per_question"][mode]) == 32
        )
        assert data["categories"][mode]["unanswerable"]["mrr"] is None
        assert data["categories"][mode]["cross_lingual"]["question_count"] == 8
        assert ("generation_latency_ms" in scores) is with_llm
        if with_llm:
            assert scores["citation_accuracy"] == (0 if mode == "vector" else 1)
            assert scores["answer_fact_recall"] == scores["citation_verified_rate"] == 1
            expected_support = 0 if mode == "vector" else 1
            assert scores["claim_citation_support"] == expected_support
            assert scores["supported_fact_recall"] == expected_support
            assert data["categories"][mode]["unanswerable"]["claim_citation_support"] is None
            assert "fact_citations" in data["per_question"][mode][0]
            assert (
                scores["generation_latency_ms"]["n"] == 24
                and scores["total_latency_ms"]["n"] == 32
            )
    assert json.loads((tmp_path / "latest.json").read_text(encoding="utf-8")) == data
    report = (tmp_path / "report.md").read_text(encoding="utf-8")
    assert "| Metric | keyword | vector | hybrid |" in report
    assert "## Cross Lingual" in report and "| Retrieval P95 (ms)" in report
    assert ("Citation Accuracy" in report) is with_llm
    assert ("Claim Citation Support" in report) is with_llm


def test_runner_defaults_hard_reports_to_separate_directory_and_selects_modes(
    tmp_path, monkeypatch,
):
    monkeypatch.chdir(tmp_path)
    smoke = tmp_path / "eval/results/latest.json"
    smoke.parent.mkdir(parents=True)
    smoke.write_text("smoke", encoding="utf-8")
    retriever = Mock(spec=RetrievalEngine)
    retriever.search.return_value = []
    data = run_evaluation(
        RAGService(retriever, Mock(spec=LLMProvider)),
        split=EvaluationSplit.HARD,
        modes=(RetrievalMode.VECTOR, RetrievalMode.HYBRID),
    )
    assert data["metadata"]["split"] == "hard"
    assert "hybrid_reranker" not in data["metadata"]
    assert data["metadata"]["dataset"] == "dataset-hard.json"
    assert data["metadata"]["question_count"] == 16
    assert list(data["summary"]) == ["vector", "hybrid"]
    assert retriever.search.call_count == 32
    assert {call.args[1] for call in retriever.search.call_args_list} == {
        RetrievalMode.VECTOR, RetrievalMode.HYBRID,
    }
    assert smoke.read_text(encoding="utf-8") == "smoke"
    assert json.loads((smoke.parent / "hard/latest.json").read_text(encoding="utf-8")) == data
    assert "| Metric | vector | hybrid |" in (
        smoke.parent / "hard/report.md"
    ).read_text(encoding="utf-8")
    assert "| --- | ---: | ---: |" in (
        smoke.parent / "hard/report.md"
    ).read_text(encoding="utf-8").splitlines()


def test_runner_labels_reranked_hybrid_reports(tmp_path):
    retriever = Mock(spec=RetrievalEngine)
    retriever.search.return_value = []
    settings = Settings(hybrid_rerank=True, hybrid_rerank_candidates=8)
    data = run_evaluation(
        RAGService(retriever, Mock(spec=LLMProvider), settings),
        split=EvaluationSplit.HARD,
        modes=(RetrievalMode.HYBRID,),
        output_dir=tmp_path,
    )
    assert data["metadata"]["hybrid_reranker"]["candidates"] == 8
    report = (tmp_path / "report.md").read_text(encoding="utf-8")
    assert "Hybrid reranker: BAAI/bge-reranker-v2-m3" in report
    assert "up to 8 candidates" in report


def test_runner_uses_all_modes_through_pgvector_with_mocked_embedding_and_chat(
    tmp_path,
):
    url = os.environ.get("TEST_DATABASE_URL")
    if not url:
        pytest.skip(
            "Set TEST_DATABASE_URL to a disposable PostgreSQL/pgvector database"
        )
    schema = "fabrikarag_eval_" + uuid4().hex
    settings = Settings(
        database_url=make_conninfo(url, options=f"-c search_path={schema},public"),
        embedding_dim=32,
    )
    embedding = Mock(spec=EmbeddingProvider, wraps=HashEmbeddingProvider(32))
    llm = Mock(spec=LLMProvider)
    llm.generate.return_value = "INSUFFICIENT_EVIDENCE: test fixture"
    with psycopg.connect(url, autocommit=True) as admin:
        admin.execute(sql.SQL("CREATE SCHEMA {}").format(sql.Identifier(schema)))
        try:
            init_db(settings=settings)
            with create_pool(settings) as pool, pool.connection() as conn:
                ingest_directory(CORPUS, conn, embedding, settings=settings)
                embedding.reset_mock()
                service = RAGService(
                    RetrievalEngine(conn, embedding, settings), llm, settings
                )
                data = run_evaluation(service, output_dir=tmp_path, with_llm=True)
        finally:
            admin.execute(
                sql.SQL("DROP SCHEMA {} CASCADE").format(sql.Identifier(schema))
            )
    assert embedding.embed.call_count == 64
    assert llm.generate.called
    exact = data["categories"]["keyword"]["exact_code_standard"]
    assert exact["hit_at_3"] >= 0.75
    assert data["summary"]["hybrid"]["unanswerable_refusal_rate"] == 1


def test_cli_exposes_eval_options():
    response = CliRunner().invoke(app, ["eval", "--help"], color=False)
    assert response.exit_code == 0, response.output
    help_text = Text.from_ansi(response.output).plain
    assert "--with-llm" in help_text and "--output-dir" in help_text
    assert "--split" in help_text and "--mode" in help_text


def test_cli_rejects_combining_builtin_split_and_custom_dataset():
    response = CliRunner().invoke(
        app, ["eval", "--split", "hard", "--dataset", "custom.json"], color=False
    )
    assert response.exit_code == 2
    assert "Choose either --split or --dataset, not both." in Text.from_ansi(response.output).plain


def test_cli_requires_separate_output_for_partial_smoke_runs():
    response = CliRunner().invoke(
        app, ["eval", "--split", "smoke", "--mode", "vector"], color=False
    )
    assert response.exit_code == 2
    assert "Use a separate --output-dir for a subset of modes" in Text.from_ansi(response.output).plain


def test_cli_protects_dashboard_report_from_subdirectory(monkeypatch, tmp_path):
    monkeypatch.chdir(CORPUS.parents[1] / "frontend")
    monkeypatch.setattr(
        "eval.runner.DASHBOARD_OUTPUT", tmp_path / "site-packages/eval/results"
    )
    response = CliRunner().invoke(
        app, ["eval", "--mode", "vector", "--output-dir", "../eval/results"], color=False
    )
    assert response.exit_code == 2, response.output
    assert "Use a separate --output-dir for a subset of modes" in Text.from_ansi(response.output).plain
