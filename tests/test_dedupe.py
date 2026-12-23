from src.retrieval.dedupe import dedupe_by_page


def hit(chunk_id: str, doc_id: str, page: int) -> dict:
    return {"chunk_id": chunk_id, "doc_id": doc_id, "page": page, "text": chunk_id}


def test_dedupe_keeps_first_chunk_of_each_page_in_order() -> None:
    hits = [hit("a", "d", 13), hit("b", "d", 10), hit("c", "d", 13), hit("e", "x", 1)]

    assert [h["chunk_id"] for h in dedupe_by_page(hits, k=5)] == ["a", "b", "e"]


def test_dedupe_fills_freed_slots_with_new_pages() -> None:
    hits = [hit("a", "d", 1), hit("b", "d", 1), hit("c", "d", 2), hit("e", "d", 3)]

    assert [h["page"] for h in dedupe_by_page(hits, k=3)] == [1, 2, 3]


def test_dedupe_treats_same_page_number_in_other_doc_as_different() -> None:
    hits = [hit("a", "doc-a", 1), hit("b", "doc-b", 1)]

    assert len(dedupe_by_page(hits, k=5)) == 2


def test_dedupe_returns_at_most_k_pages() -> None:
    hits = [hit(str(i), "d", i) for i in range(10)]

    assert len(dedupe_by_page(hits, k=5)) == 5


def test_dedupe_of_no_hits_is_empty() -> None:
    assert dedupe_by_page([], k=5) == []
