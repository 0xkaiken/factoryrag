import json
import re
import unicodedata
from collections.abc import Sequence
from datetime import UTC, datetime
from enum import StrEnum
from hashlib import sha256
from math import ceil, floor
from pathlib import Path
from statistics import mean
from tempfile import NamedTemporaryFile
from typing import Annotated, Literal, Protocol, TypedDict

import typer
from pydantic import BaseModel, ConfigDict, Field, TypeAdapter, model_validator
from rich.console import Console

from backend.app.config import Settings
from backend.app.db.connection import create_pool
from backend.app.embeddings.provider import OllamaEmbeddingProvider
from backend.app.generation.llm import OllamaLLMProvider
from backend.app.generation.rag import Citation, QueryResult, RAGService
from backend.app.retrieval.engine import RetrievalEngine, RetrievalMode
from backend.app.retrieval.reranker import RERANKER_MODEL, RERANKER_REVISION

DEFAULT_DATASET = Path(__file__).with_name("dataset.json")
DEFAULT_OUTPUT = Path("eval/results")
DASHBOARD_OUTPUT = Path(__file__).resolve().parents[1] / DEFAULT_OUTPUT
CATEGORIES = (
    "exact_code_standard",
    "semantic_paraphrase",
    "cross_lingual",
    "unanswerable",
)


class EvaluationSplit(StrEnum):
    SMOKE = "smoke"
    HARD = "hard"


def _is_dashboard_output(destination: Path) -> bool:
    path = destination.resolve()
    if path in (DASHBOARD_OUTPUT.resolve(), DEFAULT_OUTPUT.resolve()):
        return True
    return (
        path.name == "results"
        and path.parent.name == "eval"
        and (path.parents[1] / "backend/app/main.py").is_file()
        and (path.parent / "dataset.json").is_file()
    )


def _evaluation_paths(
    split: EvaluationSplit | None,
    dataset_path: Path | str | None,
    output_dir: Path | str | None,
    modes: Sequence[RetrievalMode],
) -> tuple[Path, Path, str]:
    if dataset_path is not None:
        if split is not None:
            raise ValueError("Choose either --split or --dataset, not both.")
        dataset, destination, label = Path(dataset_path), DEFAULT_OUTPUT, "custom"
    elif split == EvaluationSplit.HARD:
        dataset = DEFAULT_DATASET.with_name("dataset-hard.json")
        destination = DEFAULT_OUTPUT / EvaluationSplit.HARD
        label = EvaluationSplit.HARD.value
    else:
        dataset, destination = DEFAULT_DATASET, DEFAULT_OUTPUT
        label = EvaluationSplit.SMOKE.value
    if output_dir is not None:
        destination = Path(output_dir)
    if (
        _is_dashboard_output(destination)
        and set(modes) != set(RetrievalMode)
    ):
        raise ValueError(
            "Use a separate --output-dir for a subset of modes; the dashboard needs all modes."
        )
    return dataset, destination, label


class EvaluationQuestion(BaseModel):
    model_config = ConfigDict(extra="forbid")

    id: str = Field(min_length=1)
    category: Literal[
        "exact_code_standard", "semantic_paraphrase", "cross_lingual", "unanswerable"
    ]
    language: Literal["tr", "en"]
    query: str = Field(min_length=1)
    expected_doc: str | None = None
    expected_page: int | None = Field(default=None, ge=1)
    expected_section_keywords: list[str] = Field(default_factory=list)
    expected_facts: list[str] = Field(default_factory=list)
    fact_aliases: dict[str, list[str]] = Field(default_factory=dict)

    @property
    def answerable(self) -> bool:
        return self.category != "unanswerable"

    @model_validator(mode="after")
    def validate_ground_truth(self) -> "EvaluationQuestion":
        if not self.query.strip():
            raise ValueError("query must not be blank")
        if self.answerable:
            if not self.expected_doc or not self.expected_facts:
                raise ValueError(
                    "answerable questions require a source document and expected facts"
                )
            if self.expected_doc.lower().endswith(".pdf") != (
                self.expected_page is not None
            ):
                raise ValueError(
                    "PDF sources require a page, and other sources must use a section"
                )
            if not self.expected_section_keywords:
                raise ValueError(
                    "answerable questions require verified section keywords"
                )
        elif (
            self.expected_doc is not None
            or self.expected_page is not None
            or self.expected_section_keywords
            or self.expected_facts
            or self.fact_aliases
        ):
            raise ValueError(
                "unanswerable questions must not declare a ground-truth answer"
            )
        if self.fact_aliases.keys() - set(self.expected_facts):
            raise ValueError("fact aliases must refer to an expected fact")
        if any(
            not value.strip()
            for value in (
                *self.expected_facts,
                *self.expected_section_keywords,
                *(alias for aliases in self.fact_aliases.values() for alias in aliases),
            )
        ):
            raise ValueError(
                "ground-truth facts, aliases and section keywords must not be blank"
            )
        return self


def _decode_dataset(raw: bytes) -> list[EvaluationQuestion]:
    data = TypeAdapter(list[EvaluationQuestion]).validate_json(raw)
    if not data or len({question.id for question in data}) != len(data):
        raise ValueError("dataset must be nonempty and question IDs must be unique")
    return data


def load_dataset(path: Path | str = DEFAULT_DATASET) -> list[EvaluationQuestion]:
    return _decode_dataset(Path(path).read_bytes())


class SourceLocation(Protocol):
    @property
    def filename(self) -> str: ...

    @property
    def page_number(self) -> int | None: ...

    @property
    def section_title(self) -> str | None: ...


_PUNCTUATION = str.maketrans(
    {"–": "-", "—": "-", "−": "-", "‑": "-", "‐": "-", "≥": ">=", "≤": "<="}
)


def _normalize(text: str) -> str:
    text = unicodedata.normalize("NFKC", text).translate(_PUNCTUATION)
    text = text.replace("İ", "i").casefold().replace("*", "").replace("\x60", "")
    text = re.sub(r"(?<![\d.,])([1-9]\d{0,2}),(?=\d{3}\b)", r"\1", text)
    text = re.sub(r"(?<=\d),(?=\d)", ".", text)
    text = re.sub(r"(?<!\w)%\s*(\d+(?:\.\d+)?)", r"\1%", text)
    text = re.sub(r"\s*([±<>]=?)\s*", r"\1", text)
    text = re.sub(
        r"(\d)\s*(%|°\s*c)", lambda match: match[1] + match[2].replace(" ", ""), text
    )
    text = re.sub(r"(?<=\d)\s*-\s*(?=[+\-\d])", "-", text)
    return " ".join(text.split())


def contains_fact(text: str, fact: str) -> bool:
    expected = _normalize(fact)
    if not expected:
        return False
    start = ""
    if expected[0].isdigit():
        start = r"(?<![\w+-])(?<!\d[.,])"
    elif expected[0] not in "<>":
        start = r"(?<!\w)"
    end = r"(?!\w|[.,]\d)" if expected[-1].isdigit() else r"(?!\w)"
    return bool(re.search(start + re.escape(expected) + end, _normalize(text)))


def location_matches(question: EvaluationQuestion, source: SourceLocation) -> bool:
    if not question.answerable or source.filename != question.expected_doc:
        return False
    if question.expected_page is not None:
        return source.page_number == question.expected_page
    section = _normalize(source.section_title or "")
    return all(
        _normalize(keyword) in section for keyword in question.expected_section_keywords
    )


def hit_at_k(ranking: Sequence[str], expected_doc: str, k: int) -> float:
    return float(expected_doc in ranking[:k])


def reciprocal_rank(ranking: Sequence[str], expected_doc: str) -> float:
    return next(
        (1 / rank for rank, name in enumerate(ranking, 1) if name == expected_doc), 0.0
    )


def citation_accuracy(
    question: EvaluationQuestion, citations: Sequence[Citation]
) -> float:
    return (
        mean(float(location_matches(question, item)) for item in citations)
        if citations
        else 0.0
    )


_CITATION_GROUP = re.compile(r"(?:\[-?\d+\][ \t]*)+")
_CITATION_INDEX = re.compile(r"\[(-?\d+)\]")
_CLAUSE_END = re.compile(
    r"[;\r\n]|[.!?](?=$|[ \t]+(?:[A-ZÇĞİÖŞÜ]|\[-?\d+\]|"
    r"[+-]?\d+(?:[.,]\d+)?[ \t]+(?:[^\W\d_]+[ \t]+){0,3}"
    r"(?i:is|are|was|were|must|should|can)\b))"
)


class FactCitation(TypedDict):
    fact: str
    status: Literal["not_found", "unsupported", "supported"]
    cited_indices: list[int]
    supporting_indices: list[int]


def _cited_clauses(answer: str) -> list[tuple[str, list[int]]]:
    clauses = []
    start = 0
    groups = list(_CITATION_GROUP.finditer(answer))
    for position, group in enumerate(groups):
        line_start = answer.rfind("\n", 0, group.start()) + 1
        if not answer[line_start : group.start()].strip():
            next_group = groups[position + 1].start() if position + 1 < len(groups) else len(answer)
            clause = _CLAUSE_END.split(answer[group.end() : next_group], maxsplit=1)[0]
        else:
            prefix = answer[start : group.start()].rstrip(" \t.!?;")
            clause = _CLAUSE_END.split(prefix)[-1]
        indices = [int(index) for index in _CITATION_INDEX.findall(group[0])]
        clauses.append((clause, indices))
        start = group.end()
    return clauses


def fact_citations(
    question: EvaluationQuestion, result: QueryResult
) -> list[FactCitation]:
    answer = result.answer if result.answer and not result.abstained else ""
    clauses = _cited_clauses(answer)
    chunks = {chunk.chunk_id: chunk for chunk in result.chunks}
    sources = {
        citation.index: chunk
        for citation in result.citations
        if (chunk := chunks.get(citation.chunk_id)) and location_matches(question, chunk)
    }
    facts: list[FactCitation] = []
    for fact in question.expected_facts:
        variants = (fact, *question.fact_aliases.get(fact, []))
        cited = dict.fromkeys(
            index
            for clause, indices in clauses
            if any(contains_fact(clause, variant) for variant in variants)
            for index in indices
        )
        supporting = [
            index
            for index in cited
            if index in sources and contains_fact(sources[index].content, fact)
        ]
        status: Literal["not_found", "unsupported", "supported"] = "not_found"
        if supporting:
            status = "supported"
        elif any(contains_fact(answer, variant) for variant in variants):
            status = "unsupported"
        facts.append(
            FactCitation(
                fact=fact,
                status=status,
                cited_indices=list(cited),
                supporting_indices=supporting,
            )
        )
    return facts


def abstention_accuracy(
    expected: Sequence[bool], actual: Sequence[bool]
) -> float | None:
    if len(expected) != len(actual):
        raise ValueError(
            "expected and actual abstention outcomes must have equal length"
        )
    return (
        mean(float(want == got) for want, got in zip(expected, actual, strict=True))
        if expected
        else None
    )


def percentile(samples: Sequence[float], quantile: float) -> float | None:
    """Linearly interpolate between adjacent sorted sample positions (quantile in [0, 1])."""
    if not 0 <= quantile <= 1:
        raise ValueError("quantile must be between 0 and 1")
    if not samples:
        return None
    values = sorted(samples)
    index = (len(values) - 1) * quantile
    lower, upper = floor(index), ceil(index)
    return values[lower] + (values[upper] - values[lower]) * (index - lower)


def _latency(samples: Sequence[float]) -> dict:
    return {
        "n": len(samples),
        "mean": mean(samples) if samples else None,
        "p50": percentile(samples, 0.50),
        "p95": percentile(samples, 0.95),
    }


def _fact_recall(
    question: EvaluationQuestion, texts: Sequence[str], *, include_aliases: bool
) -> float:
    return mean(
        float(
            any(
                contains_fact(text, variant)
                for text in texts
                for variant in (
                    fact,
                    *(question.fact_aliases.get(fact, []) if include_aliases else []),
                )
            )
        )
        for fact in question.expected_facts
    )


_RETRIEVAL_METRICS = (
    "hit_at_1",
    "hit_at_3",
    "hit_at_5",
    "mrr",
    "location_hit_at_3",
    "chunk_fact_recall_at_3",
)
_GENERATION_METRICS = (
    "citation_accuracy",
    "answer_fact_recall",
    "citation_verified_rate",
    "claim_citation_support",
    "supported_fact_recall",
)


def _score_question(
    question: EvaluationQuestion, result: QueryResult, with_llm: bool
) -> dict:
    scores: dict[str, float | None] = {}
    facts = None
    if question.expected_doc is not None:
        ranking = [chunk.filename for chunk in result.chunks]
        scores |= {
            f"hit_at_{k}": hit_at_k(ranking, question.expected_doc, k)
            for k in (1, 3, 5)
        }
        scores["mrr"] = reciprocal_rank(ranking, question.expected_doc)
        location_hits = [
            chunk for chunk in result.chunks[:3] if location_matches(question, chunk)
        ]
        scores["location_hit_at_3"] = float(bool(location_hits))
        scores["chunk_fact_recall_at_3"] = _fact_recall(
            question,
            [chunk.content for chunk in location_hits],
            include_aliases=False,
        )
        if with_llm:
            scores["citation_accuracy"] = citation_accuracy(question, result.citations)
            scores["answer_fact_recall"] = _fact_recall(
                question,
                [result.answer] if result.answer and not result.abstained else [],
                include_aliases=True,
            )
            scores["citation_verified_rate"] = float(result.citation_verified)
            facts = fact_citations(question, result)
            found = sum(fact["status"] != "not_found" for fact in facts)
            supported = sum(fact["status"] == "supported" for fact in facts)
            scores["claim_citation_support"] = supported / found if found else None
            scores["supported_fact_recall"] = supported / len(facts)
    source_fields = {
        "chunk_id",
        "document_id",
        "filename",
        "page_number",
        "section_title",
        "score",
    }
    return {
        **question.model_dump(exclude={"fact_aliases"}),
        "expected_abstention": not question.answerable,
        "abstained": result.abstained,
        "abstention_reason": result.abstention_reason,
        "answer": result.answer,
        "citation_verified": result.citation_verified,
        "citations": [
            cite.model_dump(exclude={"snippet"}) for cite in result.citations
        ],
        "chunks": [chunk.model_dump(include=source_fields) for chunk in result.chunks],
        "latency_ms": result.latency.model_dump(),
        "scores": scores,
        **({"fact_citations": facts} if facts is not None else {}),
    }


def _average(values: Sequence[float]) -> float | None:
    return mean(values) if values else None


def _aggregate(rows: Sequence[dict], with_llm: bool) -> dict:
    answerable = [row for row in rows if not row["expected_abstention"]]
    unanswerable = [row for row in rows if row["expected_abstention"]]
    metrics = _RETRIEVAL_METRICS + (_GENERATION_METRICS if with_llm else ())
    summary = {
        "question_count": len(rows),
        "answerable_count": len(answerable),
        "unanswerable_count": len(unanswerable),
        **{
            metric: _average(
                [
                    value
                    for row in answerable
                    if (value := row["scores"][metric]) is not None
                ]
            )
            for metric in metrics
        },
        "abstention_accuracy": abstention_accuracy(
            [row["expected_abstention"] for row in rows],
            [row["abstained"] for row in rows],
        ),
        "unanswerable_refusal_rate": _average(
            [float(row["abstained"]) for row in unanswerable]
        ),
        "false_refusal_rate": _average([float(row["abstained"]) for row in answerable]),
        "retrieval_latency_ms": _latency(
            [row["latency_ms"]["retrieval_ms"] for row in rows]
        ),
    }
    if with_llm:
        summary["generation_latency_ms"] = _latency(
            [
                row["latency_ms"]["generation_ms"]
                for row in rows
                if row["latency_ms"]["generation_ms"] > 0
            ]
        )
        summary["total_latency_ms"] = _latency(
            [row["latency_ms"]["total_ms"] for row in rows]
        )
    return summary


_DISPLAY = {
    "question_count": "Questions",
    "hit_at_1": "Hit@1",
    "hit_at_3": "Hit@3",
    "hit_at_5": "Hit@5",
    "mrr": "MRR",
    "location_hit_at_3": "Location Hit@3",
    "chunk_fact_recall_at_3": "Chunk Fact Recall@3",
    "abstention_accuracy": "Abstention Accuracy",
    "unanswerable_refusal_rate": "Unanswerable Refusal Rate",
    "false_refusal_rate": "False Refusal Rate",
    "citation_accuracy": "Citation Accuracy",
    "answer_fact_recall": "Answer Fact Recall",
    "citation_verified_rate": "Citation Verified Rate",
    "claim_citation_support": "Claim Citation Support",
    "supported_fact_recall": "Supported Fact Recall",
}


def _report(data: dict) -> str:
    metadata = data["metadata"]
    lines = [
        "# FabrikaRAG evaluation",
        "",
        f"- Timestamp (UTC): {metadata['timestamp']}",
        f"- Split: {metadata['split']} (`{metadata['dataset']}`)",
        f"- Questions: {metadata['question_count']} • top-k chunks: {metadata['top_k']}",
        f"- Embedding model: {metadata['embedding_model']}",
        *(
            [
                (
                    f"- Hybrid reranker: {reranker['model']} ({reranker['revision']}, CPU); "
                    f"up to {reranker['candidates']} candidates"
                )
            ]
            if (reranker := metadata.get("hybrid_reranker"))
            else []
        ),
        f"- Chat model: {metadata['chat_model']} ({'enabled' if metadata['with_llm'] else 'disabled'})",
        "",
        (
            "Document ranks count chunks. Location and chunk fact recall require the expected document "
            "and page (PDF) or section (DOCX/Markdown). Retrieval and answer metrics exclude unanswerable "
            "questions. Citation accuracy averages each answerable question’s fraction of mapped "
            "citations at the expected location; no citations count as zero. Fact recall matches "
            "normalized text and accepts curated aliases for answers; it does not verify entailment. "
            "A dash means no applicable questions or samples."
        ),
        "",
    ]
    if metadata["with_llm"]:
        lines.extend(
            [
                (
                    "Claim citation support is the fraction of mentioned gold facts with a local "
                    "citation to a gold-location chunk that contains the fact. It averages over "
                    "questions with at least one matched fact. Supported fact recall counts all "
                    "gold facts, including omissions. Both are lexical checks, not entailment "
                    "judgments, and do not score claims outside the annotated facts."
                ),
                "",
            ]
        )
    lines.extend(
        [
            "Generation latency includes only calls that reached the model."
            if metadata["with_llm"]
            else "Refusal rates here measure the pre-generation gate only.",
            "",
        ]
    )

    def number(value: float | None, places: int = 3) -> str:
        return f"{value:.{places}f}" if value is not None else "—"

    for category in (None, *CATEGORIES):
        label = "Overall" if category is None else category.replace("_", " ").title()
        summary = [
            overall if category is None else data["categories"][mode][category]
            for mode, overall in data["summary"].items()
        ]
        lines.extend(
            [
                f"## {label}",
                "",
                "| Metric | " + " | ".join(data["summary"]) + " |",
                "| --- |" + " ---: |" * len(summary),
            ]
        )
        for key, name in _DISPLAY.items():
            if key in summary[0]:
                cells = [
                    number(item[key], 0 if key == "question_count" else 3)
                    for item in summary
                ]
                lines.append("| " + " | ".join([name, *cells]) + " |")
        for stage in ("retrieval", "generation", "total"):
            key = f"{stage}_latency_ms"
            if key in summary[0]:
                for stat in ("mean", "p50", "p95"):
                    cells = [number(item[key][stat], 2) for item in summary]
                    lines.append(
                        f"| {stage.title()} {stat.upper()} (ms) | "
                        + " | ".join(cells)
                        + " |"
                    )
        lines.append("")
    return "\n".join(lines).rstrip() + "\n"


def _write(path: Path, text: str) -> None:
    temp_path = None
    try:
        with NamedTemporaryFile(
            mode="w", encoding="utf-8", dir=path.parent, delete=False
        ) as handle:
            temp_path = Path(handle.name)
            handle.write(text)
        temp_path.replace(path)
    finally:
        if temp_path is not None:
            temp_path.unlink(missing_ok=True)


def run_evaluation(
    service: RAGService,
    *,
    split: EvaluationSplit | None = None,
    dataset_path: Path | str | None = None,
    output_dir: Path | str | None = None,
    modes: Sequence[RetrievalMode] = tuple(RetrievalMode),
    with_llm: bool = False,
    top_k: int = 5,
) -> dict:
    if top_k < 5:
        raise ValueError("top_k must be at least 5 to calculate Hit@5")
    if not modes:
        raise ValueError("Choose at least one retrieval mode")
    dataset_path, destination, label = _evaluation_paths(
        split, dataset_path, output_dir, modes
    )
    raw = dataset_path.read_bytes()
    dataset = _decode_dataset(raw)
    settings = service.settings
    data = {
        "available": True,
        "metadata": {
            "timestamp": datetime.now(UTC).isoformat(),
            "split": label,
            "dataset": dataset_path.name,
            "dataset_sha256": sha256(raw).hexdigest(),
            "question_count": len(dataset),
            "top_k": top_k,
            "with_llm": with_llm,
            "embedding_model": settings.ollama_embed_model,
            "chat_model": settings.ollama_chat_model,
            "embedding_dim": settings.embedding_dim,
            "abstention_min_vector_score": settings.abstention_min_vector_score,
            "abstention_min_keyword_score": settings.abstention_min_keyword_score,
            "hybrid_keyword_weight": settings.hybrid_keyword_weight,
            "hybrid_vector_weight": settings.hybrid_vector_weight,
            "rrf_k": settings.rrf_k,
        },
        "summary": {},
        "categories": {},
        "per_question": {},
    }
    for mode in dict.fromkeys(modes):
        rows = [
            _score_question(
                question,
                service.query(question.query, mode, top_k, generate=with_llm),
                with_llm,
            )
            for question in dataset
        ]
        data["summary"][mode.value] = _aggregate(rows, with_llm)
        data["categories"][mode.value] = {
            category: _aggregate(
                [row for row in rows if row["category"] == category], with_llm
            )
            for category in CATEGORIES
        }
        data["per_question"][mode.value] = rows

    if settings.hybrid_rerank and RetrievalMode.HYBRID in modes:
        data["metadata"]["hybrid_reranker"] = {
            "model": RERANKER_MODEL,
            "revision": RERANKER_REVISION,
            "candidates": settings.hybrid_rerank_candidates,
        }
    destination.mkdir(parents=True, exist_ok=True)
    _write(destination / "report.md", _report(data))
    _write(
        destination / "latest.json",
        json.dumps(data, ensure_ascii=False, indent=2, allow_nan=False) + "\n",
    )
    return data


def main(
    with_llm: Annotated[
        bool,
        typer.Option(help="Generate answers and score citations and answer facts."),
    ] = False,
    split: Annotated[
        EvaluationSplit | None,
        typer.Option(help="Built-in question split (defaults to smoke)."),
    ] = None,
    dataset_path: Annotated[
        Path | None, typer.Option("--dataset", help="Path to custom evaluation questions.")
    ] = None,
    output_dir: Annotated[
        Path | None, typer.Option("--output-dir", help="Override the split's report directory.")
    ] = None,
    mode: Annotated[
        list[RetrievalMode] | None,
        typer.Option("--mode", help="Select a retrieval mode. Repeat to compare modes; default: all."),
    ] = None,
    top_k: Annotated[
        int, typer.Option(min=5, help="Number of retrieved chunks (at least 5).")
    ] = 5,
) -> None:
    """Benchmark keyword, vector, and hybrid retrieval against the evaluation dataset."""
    modes = mode or tuple(RetrievalMode)
    try:
        dataset, destination, _ = _evaluation_paths(split, dataset_path, output_dir, modes)
    except ValueError as error:
        raise typer.BadParameter(str(error)) from error
    settings = Settings()
    embedder = OllamaEmbeddingProvider(settings)
    llm = OllamaLLMProvider(settings)
    with create_pool(settings) as pool, pool.connection() as conn:
        expected = {
            item.expected_doc
            for item in load_dataset(dataset)
            if item.expected_doc
        }
        indexed = {row[0] for row in conn.execute("SELECT filename FROM documents")}
        if missing := sorted(expected - indexed):
            ingest = (
                "fabrikarag ingest --path data/documents/hard"
                if split == EvaluationSplit.HARD
                else "fabrikarag ingest"
            )
            Console(stderr=True).print(
                f"Index the evaluation corpus with {ingest} first. Missing: "
                + ", ".join(missing),
                markup=False,
            )
            raise typer.Exit(code=1)
        service = RAGService(RetrievalEngine(conn, embedder, settings), llm, settings)
        run_evaluation(
            service,
            split=split,
            dataset_path=dataset_path,
            output_dir=output_dir,
            modes=modes,
            with_llm=with_llm,
            top_k=top_k,
        )
    Console().print(
        f"Evaluation written to {destination / 'latest.json'} and {destination / 'report.md'}.",
        markup=False,
    )


if __name__ == "__main__":
    typer.run(main)
