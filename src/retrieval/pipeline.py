"""The retrieval pipeline used by the API, the CLI and the eval runner."""

from src.config import get_settings
from src.retrieval.index import search
from src.retrieval.rerank import get_reranker, rerank


def retrieve(question: str, k: int = 5) -> list[dict]:
    """Return the k chunks most relevant to the question.

    With reranking on, vector search fetches `rerank_candidates` chunks and a cross-encoder
    picks the best k, so a relevant chunk ranked low by vector similarity can still surface.
    """
    settings = get_settings()
    if not settings.rerank_enabled:
        return search(question, k)
    candidates = search(question, max(k, settings.rerank_candidates))
    return rerank(question, candidates, get_reranker(settings.rerank_model), k)
