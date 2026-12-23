"""Re-order retrieved chunks with a cross-encoder."""

from functools import lru_cache
from typing import Protocol

from sentence_transformers import CrossEncoder

MAX_LENGTH = 512  # tokens per (question, chunk) pair; chunks are at most 500


class Reranker(Protocol):
    def score(self, question: str, texts: list[str]) -> list[float]: ...


class CrossEncoderReranker:
    """Scores each (question, chunk) pair jointly, which judges relevance better than
    comparing two separately computed embeddings."""

    def __init__(self, model_name: str) -> None:
        self._model = CrossEncoder(model_name, max_length=MAX_LENGTH)

    def score(self, question: str, texts: list[str]) -> list[float]:
        if not texts:
            return []
        scores = self._model.predict([(question, text) for text in texts])
        return [float(s) for s in scores]


@lru_cache(maxsize=1)
def get_reranker(model_name: str) -> Reranker:
    """Load the model once per process; it is large and slow to load."""
    return CrossEncoderReranker(model_name)


def rerank(question: str, hits: list[dict], reranker: Reranker, k: int) -> list[dict]:
    """Return the k hits the reranker scores highest, each with a `rerank_score`.

    The vector `score` is kept so citations still show retrieval similarity.
    """
    scores = reranker.score(question, [h["text"] for h in hits])
    scored = [{**h, "rerank_score": s} for h, s in zip(hits, scores, strict=True)]
    return sorted(scored, key=lambda h: h["rerank_score"], reverse=True)[:k]
