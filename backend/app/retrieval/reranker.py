from collections.abc import Sequence
from functools import lru_cache
from threading import Lock
from typing import Protocol

RERANKER_MODEL = "BAAI/bge-reranker-v2-m3"
RERANKER_REVISION = "953dc6f6f85a1b2dbfca4c34a2796e7dde08d41e"
_MODEL_LOAD_LOCK = Lock()


class Reranker(Protocol):
    def score(self, query: str, passages: Sequence[str]) -> Sequence[float]: ...


@lru_cache(maxsize=1)
def _load_model():
    try:
        from sentence_transformers import CrossEncoder
    except ImportError as error:
        raise RuntimeError(
            "Hybrid reranking requires the optional dependency: pip install '.[rerank]'"
        ) from error
    return CrossEncoder(
        RERANKER_MODEL, revision=RERANKER_REVISION, device="cpu", max_length=512
    )


class CrossEncoderReranker:
    def score(self, query: str, passages: Sequence[str]) -> list[float]:
        with _MODEL_LOAD_LOCK:
            model = _load_model()
        scores = model.predict(
            [(query, passage) for passage in passages],
            batch_size=4,
            show_progress_bar=False,
        )
        return [float(score) for score in scores]
