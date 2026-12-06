from contextlib import asynccontextmanager
from pathlib import Path

import httpx
from fastapi import FastAPI, Request
from fastapi.concurrency import run_in_threadpool
from fastapi.middleware.cors import CORSMiddleware
from fastapi.responses import JSONResponse

from backend.app.api.routes import health, router
from backend.app.config import Settings
from backend.app.db.connection import create_pool
from backend.app.db.schema import init_db
from backend.app.embeddings.provider import EmbeddingProvider, OllamaEmbeddingProvider
from backend.app.generation.llm import LLMError, LLMProvider, OllamaLLMProvider

_ROOT = Path(__file__).resolve().parents[2]


def create_app(
    settings: Settings | None = None,
    *,
    embedder: EmbeddingProvider | None = None,
    llm: LLMProvider | None = None,
    data_dir: Path | None = None,
    eval_path: Path | None = None,
    ollama_client: httpx.Client | None = None,
) -> FastAPI:
    settings = settings or Settings()

    @asynccontextmanager
    async def lifespan(application: FastAPI):
        await run_in_threadpool(init_db, settings=settings)
        pool = create_pool(settings)
        try:
            await run_in_threadpool(pool.open, wait=True)
            application.state.pool = pool
            yield
        finally:
            await run_in_threadpool(pool.close)
            application.state.pool = None

    application = FastAPI(title="FabrikaRAG", lifespan=lifespan)
    application.state.settings = settings
    application.state.embedder = (
        embedder if embedder is not None else OllamaEmbeddingProvider(settings)
    )
    application.state.llm = llm if llm is not None else OllamaLLMProvider(settings)
    application.state.ollama_client = ollama_client
    application.state.data_dir = data_dir if data_dir is not None else _ROOT / "data"
    application.state.eval_path = (
        eval_path if eval_path is not None else _ROOT / "eval/results/latest.json"
    )
    application.add_middleware(
        CORSMiddleware,
        allow_origins=settings.cors_origins,
        allow_methods=["GET", "POST", "DELETE"],
        allow_headers=["*"],
    )
    application.include_router(router)
    application.add_api_route("/health", health, methods=["GET"])

    @application.exception_handler(LLMError)
    async def chat_error(_request: Request, error: LLMError) -> JSONResponse:
        return JSONResponse(status_code=502, content={"detail": str(error)})

    @application.exception_handler(httpx.HTTPError)
    async def embedding_error(
        _request: Request, _error: httpx.HTTPError
    ) -> JSONResponse:
        return JSONResponse(
            status_code=502,
            content={"detail": "Could not complete the Ollama embedding request"},
        )

    return application


app = create_app()
