from src.eval.runner import find_misses, gold_pages


def test_gold_pages_reads_doc_and_page_from_evidence() -> None:
    row = {
        "evidence": [
            {"doc": "mas-fsm-n05", "page": 3},
            {"doc": "mas-notice-658", "page": 7},
        ]
    }

    assert gold_pages(row) == {("mas-fsm-n05", 3), ("mas-notice-658", 7)}


def test_gold_pages_is_empty_when_row_has_no_evidence() -> None:
    assert gold_pages({"evidence": []}) == set()


def test_find_misses_returns_only_rows_whose_gold_page_is_not_retrieved() -> None:
    rows = [
        {"id": "hit", "question": "q1"},
        {"id": "miss", "question": "q2"},
    ]
    ranked = [
        [("doc-a", 1), ("doc-b", 2)],
        [("doc-a", 5)],
    ]
    gold = [{("doc-b", 2)}, {("doc-c", 9)}]

    assert find_misses(rows, ranked, gold) == [
        {"id": "miss", "question": "q2", "gold": [("doc-c", 9)], "got": [("doc-a", 5)]}
    ]
