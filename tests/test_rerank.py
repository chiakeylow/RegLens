from src.retrieval.rerank import rerank


class FakeReranker:
    """Scores a chunk by how many times "answer" appears in it."""

    def score(self, question: str, texts: list[str]) -> list[float]:
        return [float(text.count("answer")) for text in texts]


def make_hits(*texts: str) -> list[dict]:
    return [
        {"chunk_id": f"c{i}", "doc_id": "doc", "page": i, "text": t, "score": 0.5}
        for i, t in enumerate(texts)
    ]


def test_rerank_orders_hits_by_reranker_score_not_vector_rank() -> None:
    hits = make_hits("nothing", "answer", "answer answer")

    result = rerank("q", hits, FakeReranker(), k=3)

    assert [h["chunk_id"] for h in result] == ["c2", "c1", "c0"]


def test_rerank_returns_at_most_k_hits() -> None:
    hits = make_hits("a", "answer", "b", "answer answer")

    assert len(rerank("q", hits, FakeReranker(), k=2)) == 2


def test_rerank_keeps_vector_score_and_adds_rerank_score() -> None:
    result = rerank("q", make_hits("answer"), FakeReranker(), k=1)

    assert result[0]["score"] == 0.5
    assert result[0]["rerank_score"] == 1.0


def test_rerank_of_no_hits_is_empty() -> None:
    assert rerank("q", [], FakeReranker(), k=5) == []
