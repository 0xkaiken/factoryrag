import os
from pathlib import Path
from unittest.mock import Mock
from uuid import uuid4

import psycopg
import pytest
from psycopg import sql
from psycopg.conninfo import make_conninfo

from backend.app.config import Settings
from backend.app.db.connection import create_pool
from backend.app.db.schema import init_db
from backend.app.embeddings.provider import HashEmbeddingProvider
from backend.app.ingestion import parsers
from backend.app.ingestion.pipeline import ingest_directory, ingest_file
from backend.app.retrieval.engine import (
    RetrievalEngine,
    RetrievalFilter,
    RetrievalMode,
    RetrievedChunk,
    extract_query_codes,
    fuse_rrf,
)
from backend.app.retrieval.reranker import Reranker

CORPUS = Path(__file__).resolve().parents[1] / "data" / "documents"


@pytest.mark.parametrize(
    ("query", "expected"),
    [
        ("epx-420’nin ve PA66‑GF30‑BK'nin özellikleri?", {"EPX-420", "PA66-GF30-BK"}),
        (
            "ISO 2859–1, ISO 9001:2015 ve iso/iec 17025",
            {"ISO 2859-1", "ISO 9001:2015", "ISO/IEC 17025"},
        ),
        (
            "ASTM D1002, MIL-A-8625 Type III, FDA 21 CFR 177.2600",
            {"ASTM D1002", "MIL-A-8625", "FDA 21 CFR 177.2600"},
        ),
        (
            "QP-851, AL-6061-T6, SOP-CAL-102, WI-WLD-209",
            {"QP-851", "AL-6061-T6", "SOP-CAL-102", "WI-WLD-209"},
        ),
        (
            "UL 94 HB / IATF 16949:2016 / AS 9102",
            {"UL 94 HB", "IATF 16949:2016", "AS9102"},
        ),
        ("-30 °C ile +140 °C mi; D4-D5 hangi adım?", set()),
    ],
)
def test_extract_query_codes(query, expected):
    assert set(extract_query_codes(query)) == expected


def _hit(chunk_id, *, keyword=None, vector=None, codes=()):
    return RetrievedChunk(
        chunk_id=chunk_id,
        document_id=1,
        filename="x.md",
        title="X",
        doc_type="other",
        language="en",
        content="body",
        contextual_text="body",
        score=0.0,
        keyword_score=keyword,
        vector_score=vector,
        matched_codes=list(codes),
    )


def test_rrf_is_weighted_and_preserves_ranks_and_raw_scores_for_union():
    both = _hit(2, keyword=0.7, vector=0.12)
    keyword = [_hit(1, keyword=1.0, vector=-0.2), both]
    vector = [_hit(3, keyword=0.0, vector=0.9), _hit(2, keyword=0.7, vector=0.6)]
    fused = fuse_rrf(keyword, vector, rrf_k=10, keyword_weight=0.25, vector_weight=0.75)
    assert [hit.chunk_id for hit in fused] == [2, 3, 1]
    assert [(hit.keyword_rank, hit.vector_rank) for hit in fused] == [
        (2, 2),
        (None, 1),
        (1, None),
    ]
    assert fused[0].score == pytest.approx(0.25 / 12 + 0.75 / 12)
    assert [(hit.keyword_score, hit.vector_score) for hit in fused] == [
        (0.7, 0.6),
        (0.0, 0.9),
        (1.0, -0.2),
    ]
    assert both.score == 0.0


def test_rrf_exact_bonus_is_small_and_only_rewards_query_codes():
    keyword = [_hit(1, codes=("UNRELATED-1",)), _hit(2, codes=("EPX-420",))]
    vector = [_hit(2), _hit(1)]
    fused = fuse_rrf(
        keyword, vector, keyword_weight=0.5, vector_weight=0.5, query_codes=["EPX-420"]
    )
    assert [hit.chunk_id for hit in fused] == [2, 1]
    assert fused[0].score - fused[1].score == pytest.approx(0.1 / 61)
    assert fused[0].matched_codes == ["EPX-420"]
    assert fused[1].matched_codes == []
    assert fuse_rrf([], []) == []


@pytest.mark.parametrize(
    ("mode", "enabled", "top_k", "expected"),
    [
        (RetrievalMode.HYBRID, False, 2, [1, 2]),
        (RetrievalMode.KEYWORD, True, 2, [1, 2]),
        (RetrievalMode.VECTOR, True, 2, [1, 2]),
        (RetrievalMode.HYBRID, True, 2, [3, 1]),
        (RetrievalMode.HYBRID, True, 4, [3, 1, 2, 4]),
    ],
)
def test_reranking_is_opt_in_and_limited_to_the_hybrid_prefix(
    monkeypatch, mode, enabled, top_k, expected
):
    hits = [
        _hit(i, keyword=0.4, vector=0.8).model_copy(
            update={"contextual_text": f"passage {i}"}
        )
        for i in range(1, 5)
    ]
    reranker = Mock(spec=Reranker)
    reranker.score.return_value = [0.1, 0.1, 0.9]
    settings = Settings(hybrid_rerank=enabled, hybrid_rerank_candidates=3)
    engine = RetrievalEngine(Mock(), Mock(), settings, reranker=reranker)
    monkeypatch.setattr(engine, "_query_vector", lambda _: "[1]")
    monkeypatch.setattr(engine, "_ranked", lambda _, params, leg: hits[:params["limit"]])

    result = engine.search("What is the service limit?", mode, top_k)

    assert [hit.chunk_id for hit in result] == expected
    if enabled and mode == RetrievalMode.HYBRID:
        reranker.score.assert_called_once_with(
            "What is the service limit?", ["passage 1", "passage 2", "passage 3"]
        )
        baseline = {hit.chunk_id: hit for hit in fuse_rrf(hits, hits)}
        assert all(hit == baseline[hit.chunk_id] for hit in result)
    else:
        reranker.score.assert_not_called()


@pytest.mark.parametrize("scores", [[], [float("nan")]])
def test_reranker_must_return_one_finite_score_per_candidate(monkeypatch, scores):
    reranker = Mock(spec=Reranker)
    reranker.score.return_value = scores
    engine = RetrievalEngine(Mock(), Mock(), Settings(hybrid_rerank=True), reranker=reranker)
    monkeypatch.setattr(engine, "_query_vector", lambda _: "[1]")
    monkeypatch.setattr(engine, "_ranked", lambda *_: [_hit(1, keyword=0.4, vector=0.8)])
    with pytest.raises(ValueError, match="one finite score per candidate"):
        engine.search_hybrid("Service limit")


@pytest.fixture
def database():
    url = os.environ.get("TEST_DATABASE_URL")
    if not url:
        pytest.skip(
            "Set TEST_DATABASE_URL to a disposable PostgreSQL/pgvector database"
        )
    schema = "fabrikarag_test_" + uuid4().hex
    settings = Settings(
        database_url=make_conninfo(url, options=f"-c search_path={schema},public"),
        embedding_dim=32,
    )
    with psycopg.connect(url, autocommit=True) as admin:
        admin.execute(sql.SQL("CREATE SCHEMA {}").format(sql.Identifier(schema)))
        try:
            init_db(settings=settings)
            init_db(settings=settings)
            with create_pool(settings) as pool, pool.connection() as conn:
                yield conn, settings
        finally:
            admin.execute(
                sql.SQL("DROP SCHEMA {} CASCADE").format(sql.Identifier(schema))
            )


def test_ingestion_indexes_ocr_chunks_on_their_original_pages(database, monkeypatch):
    conn, settings = database
    monkeypatch.setenv("PDF_OCR", "true")
    settings = Settings(database_url=settings.database_url, embedding_dim=settings.embedding_dim)
    engine = Mock(side_effect=["Ölçüm sıcaklığı 23 derece.", "", "Pressure: 120 kPa."])
    monkeypatch.setattr(parsers, "ocr_pdf_page", engine)
    path = Path(__file__).with_name("fixtures") / "bilingual-scan.pdf"
    result = ingest_file(path, conn, HashEmbeddingProvider(settings.embedding_dim), settings=settings)
    assert result.chunk_count == 3
    rows = conn.execute(
        "SELECT page_number, content FROM chunks WHERE document_id = %s ORDER BY chunk_index",
        (result.document_id,),
    ).fetchall()
    assert rows == [
        (1, "This page uses embedded text."),
        (2, "Ölçüm sıcaklığı 23 derece."),
        (4, "Pressure: 120 kPa."),
    ]


def test_pgvector_ingestion_exact_keyword_vector_hybrid_and_filters(database, tmp_path):
    conn, settings = database
    embedder = HashEmbeddingProvider(settings.embedding_dim)
    results = ingest_directory(CORPUS, conn, embedder, settings=settings)
    assert len(results) == 8 and all(
        item.chunk_count and not item.skipped for item in results
    )
    assert all(
        item.skipped
        for item in ingest_directory(CORPUS, conn, embedder, settings=settings)
    )

    engine = RetrievalEngine(conn, embedder, settings)
    for query, expected_file, expected_code in (
        ("epx-420", "TDS-EPX420-EN.pdf", "EPX-420"),
        ("ISO 2859-1", "QP-851-TR.docx", "ISO 2859-1"),
        ("pa66‑gf30‑bk", "TDS-PA66GF30-TR.pdf", "PA66-GF30-BK"),
    ):
        top = engine.search(query, RetrievalMode.KEYWORD, 1)[0]
        assert top.filename == expected_file and expected_code in top.matched_codes
        assert top.keyword_rank == 1 and top.keyword_score == top.score > 1

    target = next(item for item in results if item.filename == "SOP-CAL-102-EN.md")
    filtered = RetrievalFilter(
        language="en", doc_type="sop", document_ids=[target.document_id]
    )
    vector = engine.search(
        "calibration intervals", RetrievalMode.VECTOR, filters=filtered
    )
    assert vector and all(hit.document_id == target.document_id for hit in vector)
    assert all(
        hit.vector_score == hit.score and -1.000001 <= hit.score <= 1.000001
        for hit in vector
    )
    assert engine.search("calibration", filters=RetrievalFilter(document_ids=[])) == []
    hybrid = engine.search("EPX-420 service temperature", top_k=3)
    assert hybrid[0].filename == "TDS-EPX420-EN.pdf"
    assert all(
        hit.keyword_score is not None and hit.vector_score is not None for hit in hybrid
    )
    vector_only = engine.search("zqxvfoobar", top_k=1)[0]
    assert vector_only.keyword_rank is None and vector_only.keyword_score == 0.0
    assert vector_only.vector_score is not None

    inflections = tmp_path / "words-TR.md"
    inflections.write_text(
        "# Ölçümler\n\nMikrometreler cihaz dolabında saklanır.", encoding="utf-8"
    )
    ingest_file(inflections, conn, embedder, settings=settings)
    fuzzy = engine.search_keyword("mikrometre", filters=RetrievalFilter(language="tr"))
    assert fuzzy[0].filename == inflections.name
    assert fuzzy[0].keyword_score > 0 and fuzzy[0].matched_codes == []


def test_hybrid_only_fuses_near_tie_fts_and_exact_codes(database, tmp_path):
    conn, settings = database
    scores = {"fuzzy.md": 0.81, "near.md": 0.805, "far.md": 0.50, "code.md": 0.20}

    class ControlledEmbeddings:
        def embed(self, texts):
            vectors = []
            for text in texts:
                cosine = next((score for name, score in scores.items() if name in text), 1.0)
                vectors.append([cosine, (1 - cosine**2) ** 0.5] + [0.0] * 30)
            return vectors

    embedder = ControlledEmbeddings()
    for name, body in (
        ("fuzzy.md", "Mikrometreler dolapta saklanır."),
        ("near.md", "Mikrometre ölçüm cihazıdır."),
        ("far.md", "Mikrometre seri numarası bir etikette yazılıdır."),
        ("code.md", "EPX-420 is stored dry."),
    ):
        path = tmp_path / name
        path.write_text(f"# Inspection\n\n{body}", encoding="utf-8")
        ingest_file(path, conn, embedder, settings=settings)

    engine = RetrievalEngine(conn, embedder, settings)
    assert {hit.filename for hit in engine.search_keyword("mikrometre")} == {
        "fuzzy.md", "near.md", "far.md",
    }
    near, fuzzy, far, _ = engine.search_hybrid("mikrometre")
    assert [hit.filename for hit in (near, fuzzy, far)] == ["near.md", "fuzzy.md", "far.md"]
    assert near.keyword_rank == 1
    assert all(hit.keyword_rank is None and hit.keyword_score > 0 for hit in (fuzzy, far))
    exact = engine.search_hybrid("EPX-420", top_k=1)[0]
    assert exact.filename == "code.md" and exact.matched_codes == ["EPX-420"]


def test_pgvector_atomic_refresh_dedup_and_rollback(database, tmp_path):
    conn, settings = database
    embedder = HashEmbeddingProvider(settings.embedding_dim)
    source = tmp_path / "source.md"
    source.write_text("# Initial\n\nOriginal material.", encoding="utf-8")
    first = ingest_file(source, conn, embedder, settings=settings)
    copy = tmp_path / "copy.md"
    copy.write_bytes(source.read_bytes())
    duplicate = ingest_file(copy, conn, embedder, settings=settings)
    assert duplicate.skipped and duplicate.document_id == first.document_id
    forced = ingest_file(source, conn, embedder, force=True, settings=settings)
    assert not forced.skipped and forced.document_id == first.document_id

    class InvalidEmbedder:
        def embed(self, texts):
            return [[float("nan")] * settings.embedding_dim for _ in texts]

    source.write_text("# Updated\n\nUpdated material.", encoding="utf-8")
    with pytest.raises(psycopg.DataError):
        ingest_file(source, conn, InvalidEmbedder(), settings=settings)
    with conn.transaction():
        assert conn.execute("SELECT title FROM documents").fetchall() == [("Initial",)]
        assert conn.execute("SELECT content FROM chunks").fetchall() == [
            ("Original material.",)
        ]
    refreshed = ingest_file(source, conn, embedder, settings=settings)
    assert refreshed.document_id == first.document_id and not refreshed.skipped
    with conn.transaction():
        assert conn.execute("SELECT title FROM documents").fetchall() == [("Updated",)]
        assert conn.execute("SELECT content FROM chunks").fetchall() == [
            ("Updated material.",)
        ]
