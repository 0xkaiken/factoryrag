import hashlib
import json
import re
from pathlib import Path
from tempfile import TemporaryDirectory
from zipfile import BadZipFile

import httpx
import psycopg
from docx.opc.exceptions import PackageNotFoundError
from fastapi import APIRouter, HTTPException, Request, Response, UploadFile
from psycopg.rows import dict_row
from psycopg_pool import PoolTimeout
from pypdf.errors import PyPdfError

from backend.app.api.schemas import (
    CompareRequest,
    DocumentResponse,
    HealthResponse,
    IngestFailureResponse,
    IngestResponse,
    QueryRequest,
    ReindexResponse,
)
from backend.app.generation.rag import CompareResult, QueryResult, RAGService
from backend.app.ingestion.parsers import (
    SUPPORTED_FORMATS,
    PdfOcrLimitError,
    parse_document,
)
from backend.app.ingestion.pipeline import (
    IngestFailure,
    IngestResult,
    find_ingest_duplicate,
    ingest_directory,
    ingest_file,
)
from backend.app.retrieval.engine import RetrievalEngine

router = APIRouter(prefix="/api")
_UPLOAD_LIMIT = 25 * 1024 * 1024


def _ollama_status(request: Request) -> tuple[bool, list[str]]:
    state = request.app.state
    url = f"{state.settings.ollama_base_url.rstrip('/')}/api/tags"
    try:
        response = (
            httpx.get(url, timeout=3.0)
            if state.ollama_client is None
            else state.ollama_client.get(url, timeout=3.0)
        )
        response.raise_for_status()
        models = response.json()["models"]
        return True, sorted(model["name"] for model in models)
    except (httpx.HTTPError, ValueError, KeyError, TypeError, AttributeError):
        return False, []


@router.get("/health")
def health(request: Request) -> HealthResponse:
    database = pgvector = False
    document_count = chunk_count = None
    if pool := getattr(request.app.state, "pool", None):
        try:
            with pool.connection(timeout=2.0) as conn:
                pgvector = conn.execute(
                    "SELECT EXISTS (SELECT FROM pg_extension WHERE extname = 'vector')"
                ).fetchone()[0]
                database = True
                document_count, chunk_count = conn.execute(
                    "SELECT (SELECT count(*) FROM documents), (SELECT count(*) FROM chunks)"
                ).fetchone()
        except (psycopg.Error, PoolTimeout):
            pass
    ollama, models = _ollama_status(request)
    return HealthResponse(
        status="ok"
        if database and pgvector and ollama and document_count is not None
        else "degraded",
        database=database,
        pgvector=pgvector,
        ollama=ollama,
        models=models,
        document_count=document_count,
        chunk_count=chunk_count,
    )


@router.post("/query")
def query(body: QueryRequest, request: Request) -> QueryResult:
    state = request.app.state
    with state.pool.connection() as conn:
        engine = RetrievalEngine(conn, state.embedder, state.settings)
        service = RAGService(engine, state.llm, state.settings)
        return service.query(
            body.query, body.mode, body.top_k, body.filters, body.generate
        )


@router.post("/compare")
def compare(body: CompareRequest, request: Request) -> CompareResult:
    state = request.app.state
    with state.pool.connection() as conn:
        engine = RetrievalEngine(conn, state.embedder, state.settings)
        service = RAGService(engine, state.llm, state.settings)
        return service.compare_modes(
            body.query, body.top_k, body.filters, body.generate
        )


@router.get("/documents")
def documents(request: Request) -> list[DocumentResponse]:
    with (
        request.app.state.pool.connection() as conn,
        conn.cursor(row_factory=dict_row) as cursor,
    ):
        cursor.execute(
            """
            SELECT d.id, d.filename, d.title, d.doc_type, d.language, d.file_format,
                d.page_count, d.product_codes, d.standards, count(c.id) AS chunk_count
            FROM documents d LEFT JOIN chunks c ON c.document_id = d.id
            GROUP BY d.id ORDER BY d.filename
            """
        )
        return [DocumentResponse(**row) for row in cursor.fetchall()]


def _upload_name(filename: str | None) -> str:
    if (
        not filename
        or filename != filename.strip()
        or re.search(r'[<>:"/\\|?*\x00-\x1f]', filename)
        or re.match(
            r"(?i)^(?:CON|PRN|AUX|NUL|COM[0-9¹²³]|LPT[0-9¹²³])(?:\.|$)", filename
        )
        or len(filename.encode("utf-8")) > 255
    ):
        raise HTTPException(status_code=422, detail="Invalid upload filename")
    if Path(filename).suffix.lower() not in SUPPORTED_FORMATS:
        raise HTTPException(
            status_code=415, detail="Upload a PDF, DOCX, or Markdown document"
        )
    return filename


@router.post("/documents/upload", status_code=201)
def upload(file: UploadFile, request: Request) -> IngestResponse:
    filename = _upload_name(file.filename)
    state = request.app.state
    uploads = state.data_dir / "uploads"
    uploads.mkdir(parents=True, exist_ok=True)
    try:
        with TemporaryDirectory(dir=uploads) as staging:
            source = Path(staging) / filename
            with source.open("wb") as destination:
                size = 0
                while block := file.file.read(1024 * 1024):
                    size += len(block)
                    if size > _UPLOAD_LIMIT:
                        raise HTTPException(
                            status_code=413, detail="Maximum upload size is 25 MiB"
                        )
                    destination.write(block)
            parsed = None
            if state.settings.pdf_ocr and source.suffix.lower() == ".pdf":
                data = source.read_bytes()
                digest = hashlib.sha256(data).hexdigest()
                with state.pool.connection() as conn, conn.transaction(), conn.cursor() as cursor:
                    if duplicate := find_ingest_duplicate(cursor, filename, digest):
                        if duplicate.filename == filename:
                            source.replace(uploads / filename)
                        return IngestResponse.model_validate(duplicate, from_attributes=True)
                parsed = parse_document(
                    source,
                    data=data,
                    pdf_ocr=True,
                    pdf_ocr_max_pages=state.settings.pdf_ocr_max_pages,
                )
            with state.pool.connection() as conn, conn.transaction():
                result = ingest_file(
                    source, conn, state.embedder, settings=state.settings, parsed=parsed
                )
                if result.filename == filename:
                    source.replace(uploads / filename)
    except PdfOcrLimitError as error:
        raise HTTPException(
            status_code=422,
            detail={
                "code": "pdf_ocr_page_limit",
                "params": {"max_pages": error.max_pages},
                "message": str(error),
            },
        ) from error
    except (ValueError, PyPdfError, BadZipFile, PackageNotFoundError) as error:
        raise HTTPException(
            status_code=422, detail="Could not ingest the uploaded document"
        ) from error
    return IngestResponse.model_validate(result, from_attributes=True)


@router.post("/documents/reindex")
def reindex(request: Request) -> ReindexResponse:
    state = request.app.state
    results: dict[int, IngestResult] = {}
    failures = []
    with state.pool.connection() as conn:
        for folder in (state.data_dir / "documents", state.data_dir / "uploads"):
            if folder.is_dir():
                for result in ingest_directory(
                    folder, conn, state.embedder, force=True, settings=state.settings
                ):
                    if isinstance(result, IngestFailure):
                        failures.append(
                            IngestFailureResponse.model_validate(result, from_attributes=True)
                        )
                    else:
                        results[result.document_id] = result
    return ReindexResponse(
        documents=[
            IngestResponse.model_validate(result, from_attributes=True)
            for result in results.values()
        ],
        failures=failures,
    )


@router.delete("/documents/{document_id}", status_code=204)
def delete_document(document_id: int, request: Request) -> Response:
    state = request.app.state
    with state.pool.connection() as conn, conn.transaction():
        deleted = conn.execute(
            "DELETE FROM documents WHERE id = %s RETURNING filename", (document_id,)
        ).fetchone()
        if deleted is None:
            raise HTTPException(status_code=404, detail="Document not found")
        filename = deleted[0]
        if (
            Path(filename).name == filename
            and "/" not in filename
            and "\\" not in filename
        ):
            (state.data_dir / "uploads" / filename).unlink(missing_ok=True)
    return Response(status_code=204)


@router.get("/eval/latest")
def latest_eval(request: Request) -> dict:
    try:
        result = json.loads(request.app.state.eval_path.read_text(encoding="utf-8"))
    except FileNotFoundError:
        return {"available": False}
    except (OSError, ValueError) as error:
        raise HTTPException(
            status_code=500, detail="Could not read the latest evaluation"
        ) from error
    if not isinstance(result, dict):
        raise HTTPException(status_code=500, detail="Invalid evaluation result")
    return result
