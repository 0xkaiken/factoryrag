import os
import warnings
from contextlib import contextmanager
from pathlib import Path
from unittest.mock import Mock
from uuid import uuid4

import httpx
import psycopg
import pytest
from psycopg import sql
from psycopg.conninfo import make_conninfo

from backend.app.config import Settings
from backend.app.embeddings.provider import EmbeddingProvider, HashEmbeddingProvider
from backend.app.generation.llm import LLMError, LLMProvider
from backend.app.ingestion import parsers
from backend.app.main import create_app


@contextmanager
def client_for(app, *, lifespan=True):
    with warnings.catch_warnings():
        warnings.filterwarnings(
            "ignore", message=r"Using .httpx. with .starlette.testclient. is deprecated"
        )
        from fastapi.testclient import TestClient

    client = TestClient(app)
    if lifespan:
        with client as started:
            yield started
    else:
        try:
            yield client
        finally:
            client.close()


@pytest.fixture
def api(tmp_path):
    url = os.environ.get("TEST_DATABASE_URL")
    if not url:
        pytest.skip(
            "Set TEST_DATABASE_URL to a disposable PostgreSQL/pgvector database"
        )
    schema = "fabrikarag_api_" + uuid4().hex
    settings = Settings(
        database_url=make_conninfo(url, options=f"-c search_path={schema},public"),
        embedding_dim=32,
    )
    llm = Mock(spec=LLMProvider)
    llm.generate.return_value = "The EPX-420 limits are −40 °C to +180 °C. [1]"
    embedder = Mock(spec=EmbeddingProvider, wraps=HashEmbeddingProvider(32))

    def tags(request):
        assert request.url.path == "/api/tags"
        return httpx.Response(
            200, json={"models": [{"name": "qwen2.5:3b"}, {"name": "bge-m3:latest"}]}
        )

    with (
        psycopg.connect(url, autocommit=True) as admin,
        httpx.Client(transport=httpx.MockTransport(tags)) as ollama,
    ):
        admin.execute(sql.SQL("CREATE SCHEMA {}").format(sql.Identifier(schema)))
        try:
            app = create_app(
                settings,
                embedder=embedder,
                llm=llm,
                data_dir=tmp_path,
                ollama_client=ollama,
            )
            with client_for(app) as client:
                yield client, llm, embedder
            assert app.state.pool is None
        finally:
            admin.execute(
                sql.SQL("DROP SCHEMA {} CASCADE").format(sql.Identifier(schema))
            )


def _upload(client, *, filename="TDS-DEMO-EN.md"):
    return client.post(
        "/api/documents/upload",
        files={
            "file": (
                filename,
                "# EPX-420\n\nService limits: −40 °C to +180 °C.".encode(),
                "text/markdown",
            )
        },
    )


def test_upload_health_document_list_query_compare_and_delete(api, tmp_path):
    client, llm, embedder = api
    assert client.get("/api/documents").json() == []
    upload = _upload(client)
    assert upload.status_code == 201
    indexed = upload.json()
    assert indexed["chunk_count"] == 1 and not indexed["skipped"]
    assert (tmp_path / "uploads" / indexed["filename"]).is_file()
    assert _upload(client).json()["skipped"]
    assert embedder.embed.call_count == 1

    health = client.get("/api/health").json()
    assert health == {
        "status": "ok",
        "database": True,
        "pgvector": True,
        "ollama": True,
        "models": ["bge-m3:latest", "qwen2.5:3b"],
        "document_count": 1,
        "chunk_count": 1,
    }
    assert client.get("/health").json() == health
    (document,) = client.get("/api/documents").json()
    assert document["id"] == indexed["document_id"] and document["product_codes"] == [
        "EPX-420"
    ]

    question = "What are the EPX-420 service limits?"
    answer_response = client.post(
        "/api/query", json={"query": question, "mode": "keyword", "top_k": 1}
    )
    assert answer_response.status_code == 200
    answer = answer_response.json()
    assert answer["citation_verified"] and "[1]" in answer["answer"]
    assert answer["citations"][0]["filename"] == "TDS-DEMO-EN.md"
    llm.generate.assert_called_once()

    compared = client.post("/api/compare", json={"query": question, "top_k": 1}).json()
    assert set(compared["results"]) == {"keyword", "vector", "hybrid"}
    assert compared["document_overlap"]["all_three"] == 1
    assert all(result["answer"] is None for result in compared["results"].values())
    llm.generate.assert_called_once()

    endpoint = f"/api/documents/{indexed['document_id']}"
    assert client.delete(endpoint).status_code == 204
    assert not (tmp_path / "uploads" / indexed["filename"]).exists()
    assert client.delete(endpoint).status_code == 404
    assert client.get("/api/health").json()["chunk_count"] == 0
    assert client.get("/api/documents").json() == []


def test_reindex_loads_the_corpus_and_llm_errors_are_reported(api, tmp_path):
    client, llm, _ = api
    corpus = tmp_path / "documents"
    corpus.mkdir()
    (corpus / "SOP-CAL-102-EN.md").write_text(
        "# Calibration\n\nCalipers: 6 months.", encoding="utf-8"
    )
    reindex = client.post("/api/documents/reindex")
    assert reindex.status_code == 200 and len(reindex.json()["documents"]) == 1
    llm.generate.side_effect = LLMError("Ollama chat request timed out")
    response = client.post("/api/query", json={"query": "Calipers", "mode": "keyword"})
    assert response.status_code == 502
    assert response.json() == {"detail": "Ollama chat request timed out"}


def test_pdf_upload_runs_ocr_between_db_checkouts(api, monkeypatch):
    client, _, _ = api
    state = client.app.state
    monkeypatch.setattr(state.settings, "pdf_ocr", True)
    connection = state.pool.connection
    events = []

    @contextmanager
    def checkout():
        events.append("checkout")
        with connection() as conn:
            yield conn
        events.append("release")

    def read_page(_data, index):
        assert events == ["checkout", "release"]
        return "" if index == 2 else "Recovered text."

    monkeypatch.setattr(state.pool, "connection", checkout)
    engine = Mock(side_effect=read_page)
    monkeypatch.setattr(parsers, "ocr_pdf_page", engine)
    scan = Path(__file__).with_name("fixtures") / "bilingual-scan.pdf"
    response = client.post(
        "/api/documents/upload", files={"file": (scan.name, scan.read_bytes())}
    )
    assert response.status_code == 201
    assert response.json()["chunk_count"] == 3
    assert engine.call_count == 3
    assert events == ["checkout", "release", "checkout", "release"]


def test_reindex_reports_over_budget_file_and_continues(api, tmp_path, monkeypatch):
    client, _, _ = api
    settings = client.app.state.settings
    monkeypatch.setattr(settings, "pdf_ocr", True)
    monkeypatch.setattr(settings, "pdf_ocr_max_pages", 1)
    engine = Mock(return_value="Recovered text.")
    monkeypatch.setattr(parsers, "ocr_pdf_page", engine)
    corpus = tmp_path / "documents"
    corpus.mkdir()
    scan = Path(__file__).with_name("fixtures") / "bilingual-scan.pdf"
    (corpus / scan.name).write_bytes(scan.read_bytes())
    (corpus / "z-later.md").write_text("# Later\n\nStill indexed.", encoding="utf-8")
    response = client.post("/api/documents/reindex")
    assert response.status_code == 200
    result = response.json()
    assert [document["filename"] for document in result["documents"]] == ["z-later.md"]
    assert result["failures"] == [
        {
            "filename": scan.name,
            "error": "PDF exceeds the OCR page limit (1)",
            "ocr_max_pages": 1,
        }
    ]
    engine.assert_called_once_with(scan.read_bytes(), 1)


def test_pdf_upload_rejects_over_budget_without_indexing(api, tmp_path, monkeypatch):
    client, _, embedder = api
    settings = client.app.state.settings
    monkeypatch.setattr(settings, "pdf_ocr", True)
    monkeypatch.setattr(settings, "pdf_ocr_max_pages", 1)
    engine = Mock(return_value="Recovered text.")
    monkeypatch.setattr(parsers, "ocr_pdf_page", engine)
    scan = Path(__file__).with_name("fixtures") / "bilingual-scan.pdf"
    data = scan.read_bytes()
    response = client.post("/api/documents/upload", files={"file": (scan.name, data)})
    assert response.status_code == 422
    assert response.json() == {
        "detail": {
            "code": "pdf_ocr_page_limit",
            "params": {"max_pages": 1},
            "message": "PDF exceeds the OCR page limit (1)",
        }
    }
    engine.assert_called_once_with(data, 1)
    embedder.embed.assert_not_called()
    assert not (tmp_path / "uploads" / scan.name).exists()


def test_pdf_upload_skips_existing_file_before_checking_ocr_budget(api, monkeypatch):
    client, _, embedder = api
    scan = Path(__file__).with_name("fixtures") / "bilingual-scan.pdf"
    data = scan.read_bytes()
    first = client.post("/api/documents/upload", files={"file": (scan.name, data)})
    assert first.status_code == 201
    settings = client.app.state.settings
    monkeypatch.setattr(settings, "pdf_ocr", True)
    monkeypatch.setattr(settings, "pdf_ocr_max_pages", 1)
    engine = Mock()
    monkeypatch.setattr(parsers, "ocr_pdf_page", engine)

    for name in (scan.name, "duplicate.pdf"):
        repeated = client.post("/api/documents/upload", files={"file": (name, data)})
        assert repeated.status_code == 201
        assert repeated.json() == {**first.json(), "skipped": True}
    engine.assert_not_called()
    assert embedder.embed.call_count == 1


def test_unknown_code_abstains_through_api_without_calling_chat(api):
    client, llm, _ = api
    assert _upload(client).status_code == 201
    response = client.post(
        "/api/query", json={"query": "What is Ti-6Al-4V?", "mode": "hybrid"}
    )
    assert response.status_code == 200
    assert response.json()["abstention_reason"] == "unknown_code_or_standard"
    llm.generate.assert_not_called()


def test_eval_cors_request_validation_and_upload_type_without_database(tmp_path):
    latest = tmp_path / "latest.json"
    app = create_app(Settings(cors_origins=["http://localhost:5173"]), eval_path=latest)
    with client_for(app, lifespan=False) as client:
        assert client.get("/api/eval/latest").json() == {"available": False}
        latest.write_text('{"available": true, "cases": 8}', encoding="utf-8")
        assert client.get("/api/eval/latest").json() == {"available": True, "cases": 8}
        assert client.post("/api/query", json={"query": " \t "}).status_code == 422
        assert _upload(client, filename="test.exe").status_code == 415
        assert _upload(client, filename="../test.md").status_code == 422
        response = client.options(
            "/api/query",
            headers={
                "Origin": "http://localhost:5173",
                "Access-Control-Request-Method": "POST",
            },
        )
        assert response.status_code == 200
        assert (
            response.headers["access-control-allow-origin"] == "http://localhost:5173"
        )
