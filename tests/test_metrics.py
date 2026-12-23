from src.eval.metrics import citation_accuracy, estimate_cost_usd, mrr, recall_at_k

A, B, C = ("d", 1), ("d", 2), ("d", 3)


def test_mrr_example_from_guide():
    ranked = [[A, B], [B, C, A], [B, C]]  # correct page A is at rank 1, rank 3, missing
    gold = [{A}, {A}, {A}]
    assert round(mrr(ranked, gold), 2) == 0.44


def test_recall_at_k():
    ranked = [[A, B], [B, C, A], [B, C]]
    assert recall_at_k(ranked, [{A}, {A}, {A}], k=2) == 1 / 3


def test_citation_accuracy_checks_golden_document_and_page_numbers():
    answers = ["Answer [d p.1]", "Answer [d p.9]", "NOT_FOUND"]
    gold = [{A}, {A}, set()]

    assert citation_accuracy(answers, gold, [True, True, False]) == 2 / 3


def test_citation_accuracy_requires_citation_for_answerable_answers():
    assert citation_accuracy(["Answer"], [{A}], [True]) == 0.0


def test_estimate_cost_uses_hand_computed_token_rates():
    cost = estimate_cost_usd(1_000_000, 500_000, 0.15, 0.60)

    assert cost == 0.45


def test_estimate_cost_is_zero_without_hosted_token_rates():
    assert estimate_cost_usd(10_000, 2_000, None, None) == 0.0
