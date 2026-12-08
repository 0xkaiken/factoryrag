from pydantic import BaseModel, Field, field_validator

from backend.app.retrieval.engine import RetrievalFilter, RetrievalMode


class SearchRequest(BaseModel):
    query: str = Field(min_length=1)
    top_k: int | None = Field(default=None, ge=1)
    filters: RetrievalFilter | None = None

    @field_validator("query")
    @classmethod
    def strip_query(cls, query: str) -> str:
        if not query.strip():
            raise ValueError("query must not be blank")
        return query.strip()


class QueryRequest(SearchRequest):
    mode: RetrievalMode = RetrievalMode.HYBRID
    generate: bool = True


class CompareRequest(SearchRequest):
    generate: bool = False


class HealthResponse(BaseModel):
    status: str
    database: bool
    pgvector: bool
    ollama: bool
    models: list[str]
    document_count: int | None
    chunk_count: int | None


class DocumentResponse(BaseModel):
    id: int
    filename: str
    title: str
    doc_type: str
    language: str
    file_format: str
    page_count: int | None
    product_codes: list[str]
    standards: list[str]
    chunk_count: int


class IngestResponse(BaseModel):
    document_id: int
    filename: str
    chunk_count: int
    skipped: bool


class IngestFailureResponse(BaseModel):
    filename: str
    error: str
    ocr_max_pages: int


class ReindexResponse(BaseModel):
    documents: list[IngestResponse]
    failures: list[IngestFailureResponse]
