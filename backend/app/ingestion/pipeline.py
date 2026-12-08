import hashlib
from dataclasses import dataclass
from pathlib import Path

from pgvector import Vector
from psycopg import Connection, Cursor

from backend.app.config import Settings
from backend.app.embeddings.provider import EmbeddingProvider
from backend.app.ingestion.chunker import chunk_document
from backend.app.ingestion.parsers import (
    SUPPORTED_FORMATS,
    ParsedDocument,
    PdfOcrLimitError,
    parse_document,
)


@dataclass(frozen=True, slots=True)
class IngestResult:
    document_id: int
    filename: str
    chunk_count: int
    skipped: bool


@dataclass(frozen=True, slots=True)
class IngestFailure:
    filename: str
    error: str
    ocr_max_pages: int


def find_ingest_duplicate(
    cursor: Cursor, filename: str, digest: str, *, force: bool = False
) -> IngestResult | None:
    for lock in sorted(
        (f"fabrikarag:filename:{filename}", f"fabrikarag:sha256:{digest}")
    ):
        cursor.execute("SELECT pg_advisory_xact_lock(hashtextextended(%s, 0))", (lock,))
    cursor.execute("SELECT id, filename FROM documents WHERE sha256 = %s", (digest,))
    duplicate = cursor.fetchone()
    if duplicate and (not force or duplicate[1] != filename):
        cursor.execute(
            "SELECT count(*) FROM chunks WHERE document_id = %s", (duplicate[0],)
        )
        return IngestResult(
            duplicate[0], duplicate[1], cursor.fetchone()[0], skipped=True
        )
    return None


def ingest_file(
    path: str | Path,
    conn: Connection,
    embedder: EmbeddingProvider,
    force: bool = False,
    *,
    settings: Settings | None = None,
    parsed: ParsedDocument | None = None,
) -> IngestResult:
    """Refresh a file by name; identical files with other names keep their canonical row."""
    path = Path(path)
    settings = settings or Settings()
    data = path.read_bytes()
    digest = hashlib.sha256(data).hexdigest()
    with conn.transaction(), conn.cursor() as cursor:
        if duplicate := find_ingest_duplicate(cursor, path.name, digest, force=force):
            return duplicate

        document = parsed
        if document is None:
            document = parse_document(
                path, data=data, pdf_ocr=settings.pdf_ocr,
                pdf_ocr_max_pages=settings.pdf_ocr_max_pages,
            )
        chunks = chunk_document(document, settings.chunk_size, settings.chunk_overlap)
        if not chunks:
            raise ValueError(f"No extractable content in {path.name}")
        embeddings = embedder.embed([chunk.contextual_text for chunk in chunks])
        if len(embeddings) != len(chunks) or any(
            len(vector) != settings.embedding_dim for vector in embeddings
        ):
            raise ValueError("Embedding count or dimension does not match the chunks")
        cursor.execute(
            """
            INSERT INTO documents (
                filename, sha256, title, doc_type, language, file_format, page_count,
                product_codes, standards
            ) VALUES (%s, %s, %s, %s, %s, %s, %s, %s, %s)
            ON CONFLICT (filename) DO UPDATE SET
                sha256 = EXCLUDED.sha256, title = EXCLUDED.title, doc_type = EXCLUDED.doc_type,
                language = EXCLUDED.language, file_format = EXCLUDED.file_format,
                page_count = EXCLUDED.page_count, product_codes = EXCLUDED.product_codes,
                standards = EXCLUDED.standards
            RETURNING id
            """,
            (
                document.filename,
                digest,
                document.title,
                document.doc_type,
                document.language,
                document.file_format,
                document.page_count,
                document.product_codes,
                document.standards,
            ),
        )
        document_id = cursor.fetchone()[0]
        cursor.execute("DELETE FROM chunks WHERE document_id = %s", (document_id,))
        cursor.executemany(
            """
            INSERT INTO chunks (
                document_id, chunk_index, page_number, section_title, is_table, content,
                contextual_text, embedding
            ) VALUES (%s, %s, %s, %s, %s, %s, %s, %s::vector)
            """,
            [
                (
                    document_id,
                    chunk.chunk_index,
                    chunk.page_number,
                    chunk.section_title,
                    chunk.is_table,
                    chunk.content,
                    chunk.contextual_text,
                    Vector(vector).to_text(),
                )
                for chunk, vector in zip(chunks, embeddings, strict=True)
            ],
        )
        return IngestResult(document_id, document.filename, len(chunks), skipped=False)


def ingest_directory(
    dir_path: str | Path,
    conn: Connection,
    embedder: EmbeddingProvider,
    force: bool = False,
    *,
    settings: Settings | None = None,
) -> list[IngestResult | IngestFailure]:
    settings = settings or Settings()
    results: list[IngestResult | IngestFailure] = []
    for path in sorted(Path(dir_path).iterdir()):
        if not path.is_file() or path.suffix.lower() not in SUPPORTED_FORMATS:
            continue
        try:
            results.append(ingest_file(path, conn, embedder, force, settings=settings))
        except PdfOcrLimitError as error:
            results.append(IngestFailure(path.name, str(error), error.max_pages))
    return results
