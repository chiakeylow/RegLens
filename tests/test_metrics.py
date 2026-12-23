from src.eval.metrics import mrr, recall_at_k

A, B, C = ("d", 1), ("d", 2), ("d", 3)

def test_mrr_example_from_guide():
    ranked = [[A, B], [B, C, A], [B, C]]       # correct page A is at rank 1, rank 3, missing
    gold = [{A}, {A}, {A}]
    assert round(mrr(ranked, gold), 2) == 0.44

def test_recall_at_k():
    ranked = [[A, B], [B, C, A], [B, C]]
    assert recall_at_k(ranked, [{A}, {A}, {A}], k=2) == 1 / 3