from pathlib import Path

import typer
import uvicorn
from rich.console import Console
from rich.table import Table
from rich.text import Text

from backend.app.config import Settings
from backend.app.db.connection import create_pool
from backend.app.db.schema import init_db as initialize_database
from backend.app.embeddings.provider import OllamaEmbeddingProvider
from backend.app.generation.llm import OllamaLLMProvider
from backend.app.generation.rag import QueryResult, RAGService
from backend.app.ingestion.pipeline import IngestFailure, ingest_directory, ingest_file
from backend.app.retrieval.engine import RetrievalEngine, RetrievalFilter, RetrievalMode
from eval.runner import main as evaluate

app = typer.Typer(help="FabrikaRAG local technical document assistant.")
console = Console()


@app.callback()
def main() -> None:
    pass


@app.command("init-db")
def init_db() -> None:
    """Create the local PostgreSQL schema and extensions."""
    initialize_database()
    console.print("[green]Database initialized.[/green]")


@app.command()
def ingest(path: Path = Path("data/documents"), force: bool = False) -> None:
    """Index a document or all supported documents in a directory."""
    if not path.exists():
        raise typer.BadParameter(f"Path does not exist: {path}", param_hint="PATH")
    settings = Settings()
    embedder = OllamaEmbeddingProvider(settings)
    with create_pool(settings) as pool, pool.connection() as conn:
        if path.is_dir():
            results = ingest_directory(path, conn, embedder, force, settings=settings)
        else:
            results = [ingest_file(path, conn, embedder, force, settings=settings)]
    table = Table("Document", "Chunks", "Status")
    for result in results:
        if isinstance(result, IngestFailure):
            table.add_row(Text(result.filename), "-", Text(result.error))
            continue
        table.add_row(
            Text(result.filename),
            str(result.chunk_count),
            "Skipped" if result.skipped else "Indexed",
        )
    console.print(table)
    if any(isinstance(result, IngestFailure) for result in results):
        raise typer.Exit(1)


def _service(conn, settings: Settings) -> RAGService:
    engine = RetrievalEngine(conn, OllamaEmbeddingProvider(settings), settings)
    return RAGService(engine, OllamaLLMProvider(settings), settings)


def _show_result(result: QueryResult) -> None:
    console.print(
        f"[bold]{result.mode.value}[/bold] · {result.latency.total_ms:.2f} ms"
    )
    if result.answer:
        console.print(Text(result.answer))
    elif result.abstention_reason:
        console.print(f"Abstention: {result.abstention_reason}")
    table = Table("Source", "Document", "Page", "Section", "Score")
    if result.citations:
        for cite in result.citations:
            page = str(cite.page_number) if cite.page_number is not None else "—"
            table.add_row(
                f"[{cite.index}]",
                Text(cite.filename),
                page,
                Text(cite.section_title or "—"),
                f"{cite.score:.4f}",
            )
    else:
        for i, chunk in enumerate(result.chunks, start=1):
            page = str(chunk.page_number) if chunk.page_number is not None else "—"
            table.add_row(
                f"[{i}]",
                Text(chunk.filename),
                page,
                Text(chunk.section_title or "—"),
                f"{chunk.score:.4f}",
            )
    if table.row_count:
        console.print(table)
    if result.answer and not result.abstained and not result.citation_verified:
        console.print(
            "[yellow]The answer's citation indices could not be verified.[/yellow]"
        )


@app.command()
def ask(
    question: str,
    mode: RetrievalMode = RetrievalMode.HYBRID,
    top_k: int | None = typer.Option(None, min=1),
    language: str | None = None,
    doc_type: str | None = None,
    generate: bool = True,
) -> None:
    """Ask a document-grounded question or inspect retrieval with --no-generate."""
    settings = Settings()
    filters = RetrievalFilter(language=language, doc_type=doc_type)
    with create_pool(settings) as pool, pool.connection() as conn:
        result = _service(conn, settings).query(
            question, mode, top_k, filters, generate
        )
    _show_result(result)


@app.command()
def compare(
    question: str,
    top_k: int | None = typer.Option(None, min=1),
    language: str | None = None,
    doc_type: str | None = None,
    generate: bool = False,
) -> None:
    """Compare keyword, vector, and hybrid ranking; add --generate to compare answers."""
    settings = Settings()
    filters = RetrievalFilter(language=language, doc_type=doc_type)
    with create_pool(settings) as pool, pool.connection() as conn:
        comparison = _service(conn, settings).compare_modes(
            question, top_k, filters, generate
        )
    for result in comparison.results.values():
        _show_result(result)
    overlap = Table("Modes", "Shared documents")
    for modes, count in comparison.document_overlap.items():
        overlap.add_row(modes, str(count))
    console.print(overlap)


@app.command()
def serve(host: str = "127.0.0.1", port: int = 8000) -> None:
    """Run the local API."""
    uvicorn.run("backend.app.main:app", host=host, port=port)


app.command("eval")(evaluate)
