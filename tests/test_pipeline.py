import pytest

from src.config import Settings
from src.retrieval import pipeline


class FakeReranker:
    def score(self, question: str, texts: list[str]) -> list[float]:
        return [float(len(text)) for text in texts]  # longer text ranks higher


CANDIDATES = [
    {"chunk_id": f"c{i}", "doc_id": "doc", "page": i, "text": "x" * i, "score": 1 - i / 10}
    for i in range(1, 8)
]


@pytest.fixture
def calls(monkeypatch: pytest.MonkeyPatch) -> list[int]:
    seen: list[int] = []

    def fake_search(question: str, k: int) -> list[dict]:
        seen.append(k)
        return CANDIDATES[:k]

    monkeypatch.setattr(pipeline, "search", fake_search)
    monkeypatch.setattr(pipeline, "get_reranker", lambda name: FakeReranker())
    return seen


def test_retrieve_fetches_candidates_then_reranks_to_k(
    calls: list[int], monkeypatch: pytest.MonkeyPatch
) -> None:
    settings = Settings(rerank_enabled=True, rerank_candidates=7, dedupe_pages=False)
    monkeypatch.setattr(pipeline, "get_settings", lambda: settings)

    result = pipeline.retrieve("q", k=3)

    assert calls == [7]
    assert [h["chunk_id"] for h in result] == ["c7", "c6", "c5"]


def test_retrieve_without_rerank_returns_vector_results_unchanged(
    calls: list[int], monkeypatch: pytest.MonkeyPatch
) -> None:
    settings = Settings(rerank_enabled=False, dedupe_pages=False)
    monkeypatch.setattr(pipeline, "get_settings", lambda: settings)

    result = pipeline.retrieve("q", k=3)

    assert calls == [3]
    assert [h["chunk_id"] for h in result] == ["c1", "c2", "c3"]


def test_retrieve_with_dedupe_returns_k_distinct_pages(monkeypatch: pytest.MonkeyPatch) -> None:
    duplicates = [
        {"chunk_id": f"c{i}", "doc_id": "doc", "page": i // 2, "text": "x" * (20 - i), "score": 0.5}
        for i in range(12)
    ]
    monkeypatch.setattr(pipeline, "search", lambda question, k: duplicates[:k])
    monkeypatch.setattr(pipeline, "get_reranker", lambda name: FakeReranker())
    settings = Settings(rerank_enabled=True, rerank_candidates=12, dedupe_pages=True)
    monkeypatch.setattr(pipeline, "get_settings", lambda: settings)

    result = pipeline.retrieve("q", k=5)

    assert [h["page"] for h in result] == [0, 1, 2, 3, 4]
    assert [h["chunk_id"] for h in result] == ["c0", "c2", "c4", "c6", "c8"]


def test_retrieve_with_dedupe_but_no_rerank_widens_vector_search(
    calls: list[int], monkeypatch: pytest.MonkeyPatch
) -> None:
    settings = Settings(rerank_enabled=False, rerank_candidates=7, dedupe_pages=True)
    monkeypatch.setattr(pipeline, "get_settings", lambda: settings)

    result = pipeline.retrieve("q", k=3)

    assert calls == [7]
    assert [h["chunk_id"] for h in result] == ["c1", "c2", "c3"]
