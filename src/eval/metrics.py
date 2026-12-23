import math

Page = tuple[str, int]  # (doc_id, page)


def recall_at_k(ranked: list[list[Page]], gold: list[set[Page]], k: int = 5) -> float:
    hits = sum(1 for r, g in zip(ranked, gold) if g & set(r[:k]))
    return hits / len(gold)


def mrr(ranked: list[list[Page]], gold: list[set[Page]], k: int = 5) -> float:
    total = 0.0
    for r, g in zip(ranked, gold):
        for rank, item in enumerate(r[:k], start=1):
            if item in g:
                total += 1 / rank
                break
    return total / len(gold)


def percentile(values: list[float], p: float) -> float:
    ordered = sorted(values)
    return ordered[max(0, math.ceil(p / 100 * len(ordered)) - 1)]
