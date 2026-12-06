import hashlib
import math
import re
from collections.abc import Sequence
from typing import Protocol

import httpx

from backend.app.config import Settings


class EmbeddingProvider(Protocol):
    def embed(self, texts: Sequence[str]) -> list[list[float]]: ...


class OllamaEmbeddingProvider:
    def __init__(
        self, settings: Settings | None = None, *, client: httpx.Client | None = None
    ):
        settings = settings or Settings()
        self.base_url = settings.ollama_base_url.rstrip("/")
        self.model = settings.ollama_embed_model
        self.dimension = settings.embedding_dim
        self._client = client

    def embed(self, texts: Sequence[str]) -> list[list[float]]:
        if not texts:
            return []
        if self._client is not None:
            return self._embed(self._client, texts)
        with httpx.Client(timeout=120.0) as client:
            return self._embed(client, texts)

    def _embed(self, client: httpx.Client, texts: Sequence[str]) -> list[list[float]]:
        response = client.post(
            f"{self.base_url}/api/embed",
            json={"model": self.model, "input": list(texts)},
        )
        if response.status_code == 404:
            vectors = []
            for text in texts:
                response = client.post(
                    f"{self.base_url}/api/embeddings",
                    json={"model": self.model, "prompt": text},
                )
                response.raise_for_status()
                vectors.append(response.json()["embedding"])
        else:
            response.raise_for_status()
            vectors = response.json()["embeddings"]
        if len(vectors) != len(texts) or any(
            len(vector) != self.dimension
            or not all(math.isfinite(value) for value in vector)
            for vector in vectors
        ):
            raise ValueError(
                f"Ollama returned invalid embeddings (expected dimension {self.dimension})"
            )
        return vectors


class HashEmbeddingProvider:
    """Deterministic feature hashing for tests; not a semantic embedding model."""

    def __init__(self, dimension: int = 1024):
        if dimension < 1:
            raise ValueError("Embedding dimension must be positive")
        self.dimension = dimension

    def embed(self, texts: Sequence[str]) -> list[list[float]]:
        return [self._embed_one(text) for text in texts]

    def _embed_one(self, text: str) -> list[float]:
        vector = [0.0] * self.dimension
        for token in re.findall(r"\w+", text.casefold()):
            digest = hashlib.blake2b(token.encode(), digest_size=8).digest()
            index = int.from_bytes(digest, "big") % self.dimension
            vector[index] += 1.0 if digest[0] & 1 else -1.0
        norm = math.sqrt(sum(component * component for component in vector))
        if not norm:
            vector[0] = 1.0
            return vector
        return [component / norm for component in vector]
