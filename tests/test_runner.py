from src.eval.runner import gold_pages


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
