import json
from pathlib import Path
from unittest.mock import Mock

import httpx
import pytest

from backend.app.config import Settings
from backend.app.generation.llm import LLMError, LLMProvider, OllamaLLMProvider
from backend.app.generation.rag import RAGService, detect_query_language
from backend.app.ingestion.parsers import parse_document
from backend.app.retrieval.engine import (
    RetrievalEngine,
    RetrievalFilter,
    RetrievalMode,
    RetrievedChunk,
)


def _chunk(chunk_id=1, document_id=1, **changes):
    fields = {
        "chunk_id": chunk_id,
        "document_id": document_id,
        "filename": "TDS-EPX420-EN.pdf",
        "title": "Industrial Epoxy",
        "doc_type": "tds",
        "language": "en",
        "page_number": 2,
        "section_title": "Service Limits",
        "content": "EPX-420 operates up to +180 °C.",
        "contextual_text": "[Codes: EPX-420]\nEPX-420 operates up to +180 °C.",
        "score": 0.012,
        "vector_score": 0.73,
        "keyword_score": 0.17,
    }
    return RetrievedChunk(**(fields | changes))


def _service(chunks, answer="EPX-420 supports +180 °C. [1]"):
    retriever = Mock(spec=RetrievalEngine)
    retriever.search.return_value = chunks
    llm = Mock(spec=LLMProvider)
    llm.generate.return_value = answer
    return RAGService(retriever, llm), llm


@pytest.mark.parametrize(
    ("query", "language"),
    [
        ("How long can EPX-420 be used?", "en"),
        ("EPX-420 hangi sıcaklık aralığında kullanılabilir?", "tr"),
        ("Bu malzeme kac saat kullanilir?", "tr"),
        ("What is the limit for Yüksek Sıcaklık Silikon?", "en"),
    ],
)
def test_language_detection(query, language):
    assert detect_query_language(query) == language


def test_grounded_answer_builds_labelled_context_and_resolves_exact_citations():
    chunks = [
        _chunk(),
        _chunk(
            2, content="Short-term peak is +210 °C for up to 1 hour.", page_number=3
        ),
    ]
    service, llm = _service(
        chunks, "Sürekli: +180 °C [1]. Pik: +210 °C, 1 saat [2]. [1]"
    )
    result = service.query("EPX-420 için sıcaklık sınırı nedir?")
    assert result.language == "tr" and not result.abstained and result.citation_verified
    assert [
        (cite.index, cite.chunk_id, cite.page_number) for cite in result.citations
    ] == [
        (1, 1, 2),
        (2, 2, 3),
    ]
    assert result.citations[0].section_title == "Service Limits"
    assert result.citations[0].snippet == chunks[0].content
    assert result.citations[0].score == chunks[0].score
    system, prompt = llm.generate.call_args.args
    assert all(
        term in system
        for term in (
            "Turkish (TR)",
            "only",
            "ALL numbered excerpts",
            "[1] or [2]",
            "exact values",
            "INSUFFICIENT_EVIDENCE",
            "NONE",
        )
    )
    assert "[1] Filename: TDS-EPX420-EN.pdf\nPage: 2\nSection: Service Limits" in prompt
    assert "[2] Filename: TDS-EPX420-EN.pdf\nPage: 3" in prompt
    assert "+210 °C" in prompt
    assert result.latency.retrieval_ms > 0 and result.latency.generation_ms > 0
    assert (
        result.latency.total_ms
        >= result.latency.retrieval_ms + result.latency.generation_ms
    )


@pytest.mark.parametrize(
    "code", ["HV-900", "Ti-6Al-4V", "EPX-999", "ISO 14001", "EPX-420A"]
)
def test_unknown_explicit_codes_abstain_before_generation_despite_high_scores(code):
    service, llm = _service([_chunk()])
    result = service.query(f"What is the temperature limit for {code}?")
    assert result.abstained and result.abstention_reason == "unknown_code_or_standard"
    assert "could not verify" in result.answer
    assert result.latency.generation_ms == 0 and not result.citations
    llm.generate.assert_not_called()


@pytest.mark.parametrize(
    ("chunk", "query", "accepted"),
    [
        (_chunk(product_codes=["HV-900"]), "What is the limit for HV-900?", False),
        (_chunk(standards=["ISO 14001"]), "What is the limit in ISO 14001?", True),
        (
            _chunk(contextual_text="[Codes: Ti-6Al-4V]"),
            "What is the limit for Ti-6Al-4V?",
            False,
        ),
        (_chunk(content="EPX-999 is approved."), "What is the limit for EPX-999?", True),
        (
            _chunk(section_title="EPX-999 service limits"),
            "What is the limit for EPX‑999?",
            True,
        ),
        (
            _chunk(title="EPX-999", matched_codes=["EPX-999"]),
            "What is the limit for EPX-999?",
            False,
        ),
        (
            _chunk(title="EPX-999", product_codes=["EPX-420", "EPX-999"]),
            "What is the limit for EPX-999?",
            False,
        ),
    ],
)
def test_part_codes_need_passage_evidence_but_standards_can_use_metadata(
    chunk, query, accepted
):
    service, llm = _service([chunk], "The excerpt lists the identifier. [1]")
    result = service.query(query)
    assert result.citation_verified is accepted
    assert result.abstention_reason == (None if accepted else "unknown_code_or_standard")
    assert llm.generate.call_count == int(accepted)


def test_single_epoxy_specification_passage_can_use_the_single_part_title():
    corpus = Path(__file__).resolve().parents[1] / "data" / "documents"
    document = parse_document(corpus / "TDS-EPX420-EN.pdf")
    segment = next(s for s in document.segments if "28.5 MPa" in s.text)
    assert "EPX-420" not in segment.text
    service, llm = _service(
        [_chunk(
            title=document.title,
            section_title=segment.section_title,
            content=segment.text,
            product_codes=document.product_codes,
        )],
        "28.5 MPa [1]",
    )
    result = service.query(
        "What lap shear strength does EPX-420 report under ASTM D1002?",
        RetrievalMode.KEYWORD,
        top_k=1,
    )
    assert result.answer == "28.5 MPa [1]"
    llm.generate.assert_called_once()
    _, prompt = llm.generate.call_args.args
    assert "Section: Thermal and mechanical properties\n" f"Title: {document.title}\n" in prompt


@pytest.mark.parametrize(
    ("additional_chunks", "reason"),
    [
        ([], "unknown_code_or_standard"),
        (
            [_chunk(2, content="EPX-421 operates up to +150 °C.", vector_score=0.2)],
            "low_evidence_score",
        ),
        ([_chunk(2, content="EPX-421 operates up to +150 °C.")], None),
    ],
)
def test_each_requested_part_needs_a_qualifying_chunk(additional_chunks, reason):
    service, llm = _service([_chunk(), *additional_chunks])
    result = service.query("What are the limits for EPX-420 and EPX-421?", RetrievalMode.VECTOR)
    assert result.abstention_reason == reason
    assert llm.generate.call_count == int(reason is None)


def test_matching_standard_does_not_replace_missing_part():
    service, llm = _service([_chunk(standards=["ASTM D1002"])])
    result = service.query("What lap shear strength does EPX-420A report under ASTM D1002?")
    assert result.abstention_reason == "unknown_code_or_standard"
    llm.generate.assert_not_called()


@pytest.mark.parametrize(
    "question",
    [
        "is PA66-GF30-BK rated HB or V-0?",
        "Is PA66-GF30-BK classified as V-0 or HB?",
    ],
)
def test_standalone_flammability_rating_does_not_require_another_part(question):
    service, llm = _service(
        [
            _chunk(content="PA66-GF30-BK is a glass-fiber reinforced polyamide."),
            _chunk(2, content="Alevlenebilirlik UL 94 HB"),
        ],
        "UL 94 HB [2]",
    )
    result = service.query(question)
    assert result.answer == "UL 94 HB [2]"
    llm.generate.assert_called_once()


@pytest.mark.parametrize(
    ("mode", "keyword", "vector", "abstains"),
    [
        ("keyword", 0.049, 0.9, True),
        ("vector", 1.0, 0.419, True),
        ("hybrid", 0.049, 0.419, True),
        ("hybrid", 0.05, 0.0, False),
        ("hybrid", 0.0, 0.42, False),
    ],
)
def test_gate_uses_raw_scores_for_the_requested_mode(mode, keyword, vector, abstains):
    service, llm = _service(
        [_chunk(score=10.0, keyword_score=keyword, vector_score=vector)]
    )
    result = service.query("What is the service limit?", RetrievalMode(mode))
    assert result.abstained is abstains
    assert result.abstention_reason == ("low_evidence_score" if abstains else None)
    assert llm.generate.call_count == int(not abstains)


def test_no_chunks_takes_precedence_over_unknown_codes():
    service, llm = _service([])
    result = service.query("What is HV-900?")
    assert result.abstention_reason == "no_chunks_retrieved"
    assert not result.citation_verified
    llm.generate.assert_not_called()


@pytest.mark.parametrize(
    ("question", "expected"),
    [
        ("EPX-420 için alt sınır nedir?", "yeterli kanıt bulamadım"),
        ("What is the lower limit of EPX-420?", "enough evidence"),
    ],
)
def test_model_abstention_is_clean_and_localized(question, expected):
    service, llm = _service(
        [_chunk()], "**INSUFFICIENT_EVIDENCE:** No lower limit shown. [1]"
    )
    result = service.query(question)
    assert result.abstention_reason == "insufficient_evidence" and result.abstained
    assert expected in result.answer and "INSUFFICIENT_EVIDENCE" not in result.answer
    assert not result.citations and not result.citation_verified
    llm.generate.assert_called_once()


@pytest.mark.parametrize(
    "answer,expected", [("Some text. [1] [99]", [1]), ("No citations.", [])]
)
def test_unverified_answers_do_not_map_nonexistent_sources(answer, expected):
    service, _ = _service([_chunk()], answer)
    result = service.query("What is the upper limit?")
    assert not result.citation_verified
    assert [cite.index for cite in result.citations] == expected


@pytest.mark.parametrize(
    ("markers", "normalized", "verified"),
    [
        ("[1, 2]", "[1][2]", True),
        ("[1][2]", "[1][2]", True),
        ("[Source 1] [n2] [n 1]", "[1] [2] [1]", True),
        ("[Source 1, 2, 99]", "[1][2][99]", False),
    ],
)
def test_citation_variants_resolve_and_render_as_numbered_markers(
    markers, normalized, verified
):
    service, _ = _service([_chunk(), _chunk(2)], f"Supported claim. {markers}")
    result = service.query("What is the upper limit?")
    assert result.answer == f"Supported claim. {normalized}"
    assert result.citation_verified is verified
    assert [cite.index for cite in result.citations] == [1, 2]


def test_comparison_counts_distinct_documents_and_defaults_to_retrieval_only():
    service, llm = _service([])
    service.retrieval.search.side_effect = [
        [_chunk(1, 1), _chunk(2, 1), _chunk(3, 2)],
        [_chunk(4, 1), _chunk(5, 3)],
        [_chunk(6, 1), _chunk(7, 2)],
    ]
    filters = RetrievalFilter(doc_type="tds")
    result = service.compare_modes("What is the temperature limit?", 3, filters)
    assert set(result.results) == set(RetrievalMode)
    assert result.document_overlap == {
        "keyword_vector": 1,
        "keyword_hybrid": 2,
        "vector_hybrid": 1,
        "all_three": 1,
    }
    assert all(
        item.answer is None and item.latency.generation_ms == 0
        for item in result.results.values()
    )
    assert all(
        call.args[2:] == (3, filters)
        for call in service.retrieval.search.call_args_list
    )
    llm.generate.assert_not_called()


def test_ollama_chat_request_includes_model_roles_temperature_and_timeout():
    def handler(request):
        assert request.url.path == "/api/chat"
        assert request.extensions["timeout"]["read"] == 120.0
        assert json.loads(request.content) == {
            "model": "test:3b",
            "messages": [
                {"role": "system", "content": "instructions"},
                {"role": "user", "content": "question"},
            ],
            "stream": False,
            "options": {"temperature": 0.25},
        }
        return httpx.Response(200, json={"message": {"content": " answer [1] "}})

    with httpx.Client(transport=httpx.MockTransport(handler)) as client:
        provider = OllamaLLMProvider(
            Settings(ollama_chat_model="test:3b"), client=client
        )
        assert provider.generate("instructions", "question", 0.25) == "answer [1]"


@pytest.mark.parametrize(
    ("response", "message"),
    [
        (
            httpx.Response(404, json={"error": "private details"}),
            "chat returned HTTP 404",
        ),
        (httpx.Response(200, json={}), "invalid chat response"),
        (
            httpx.Response(200, json={"message": {"content": " "}}),
            "empty or invalid answer",
        ),
    ],
)
def test_ollama_chat_errors_are_clean(response, message):
    with httpx.Client(transport=httpx.MockTransport(lambda _: response)) as client:
        provider = OllamaLLMProvider(client=client)
        with pytest.raises(LLMError, match=message) as error:
            provider.generate("instructions", "question")
    assert "private details" not in str(error.value)
