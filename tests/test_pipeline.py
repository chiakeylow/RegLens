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
    settings = Settings(rerank_enabled=True, rerank_candidates=7)
    monkeypatch.setattr(pipeline, "get_settings", lambda: settings)

    result = pipeline.retrieve("q", k=3)

    assert calls == [7]
    assert [h["chunk_id"] for h in result] == ["c7", "c6", "c5"]


def test_retrieve_without_rerank_returns_vector_results_unchanged(
    calls: list[int], monkeypatch: pytest.MonkeyPatch
) -> None:
    monkeypatch.setattr(pipeline, "get_settings", lambda: Settings(rerank_enabled=False))

    result = pipeline.retrieve("q", k=3)

    assert calls == [3]
    assert [h["chunk_id"] for h in result] == ["c1", "c2", "c3"]
