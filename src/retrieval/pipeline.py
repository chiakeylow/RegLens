"""The retrieval pipeline used by the API, the CLI and the eval runner."""

from src.config import get_settings
from src.retrieval.dedupe import dedupe_by_page
from src.retrieval.index import search
from src.retrieval.rerank import get_reranker, rerank


def retrieve(question: str, k: int = 5) -> list[dict]:
    """Return the k chunks most relevant to the question.

    Vector search fetches `rerank_candidates` chunks. With reranking on, a cross-encoder
    re-orders them, so a relevant chunk ranked low by vector similarity can still surface.
    With page de-duplication on, only the best chunk of each page is kept, so the k results
    cover k different pages.
    """
    settings = get_settings()
    if not settings.rerank_enabled and not settings.dedupe_pages:
        return search(question, k)

    candidates = search(question, max(k, settings.rerank_candidates))
    if settings.rerank_enabled:
        reranker = get_reranker(settings.rerank_model)
        candidates = rerank(question, candidates, reranker, len(candidates))
    if settings.dedupe_pages:
        return dedupe_by_page(candidates, k)
    return candidates[:k]
