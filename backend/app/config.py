from pydantic import Field, model_validator
from pydantic_settings import BaseSettings, SettingsConfigDict

from backend.app.ingestion.ocr import DEFAULT_OCR_MAX_PAGES


class Settings(BaseSettings):
    model_config = SettingsConfigDict(
        env_file=".env", env_file_encoding="utf-8", extra="ignore"
    )

    database_url: str = "postgresql://fabrikarag:fabrikarag@localhost:5432/fabrikarag"
    ollama_base_url: str = "http://localhost:11434"
    ollama_embed_model: str = "bge-m3"
    ollama_chat_model: str = "qwen2.5:3b"
    embedding_dim: int = Field(default=1024, gt=0, le=2000)
    chunk_size: int = Field(default=700, gt=0)
    chunk_overlap: int = Field(default=120, ge=0)
    pdf_ocr: bool = False
    pdf_ocr_max_pages: int = Field(default=DEFAULT_OCR_MAX_PAGES, ge=1)
    retrieval_top_k: int = Field(default=5, gt=0)
    rrf_k: int = Field(default=60, gt=0)
    hybrid_keyword_weight: float = Field(default=0.45, ge=0)
    hybrid_vector_weight: float = Field(default=0.55, ge=0)
    hybrid_rerank: bool = False
    hybrid_rerank_candidates: int = Field(default=12, ge=1, le=50)
    abstention_min_vector_score: float = Field(default=0.42, ge=-1, le=1)
    abstention_min_keyword_score: float = Field(default=0.05, ge=0)
    cors_origins: list[str] = Field(default_factory=lambda: ["http://localhost:5173"])

    @model_validator(mode="after")
    def validate_chunking_and_fusion(self) -> "Settings":
        if self.chunk_overlap >= self.chunk_size:
            raise ValueError("chunk_overlap must be less than chunk_size")
        if not (self.hybrid_keyword_weight or self.hybrid_vector_weight):
            raise ValueError("At least one hybrid retrieval weight must be positive")
        return self
