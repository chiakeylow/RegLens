import math
import re

Page = tuple[str, int]  # (doc_id, page)
CITATION = re.compile(r"\[([a-z0-9-]+)\s+p\.(\d+)\]", re.IGNORECASE)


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


def citation_accuracy(answers: list[str], gold: list[set[Page]], answerable: list[bool]) -> float:
    """Return the share of answers whose citations all match gold evidence pages.

    Answerable responses need at least one citation; unanswerable responses are correct only
    when they contain none. A citation to a non-gold page is counted as inaccurate.
    """
    scores = []
    for answer, evidence, has_answer in zip(answers, gold, answerable, strict=True):
        citations = {(doc, int(page)) for doc, page in CITATION.findall(answer)}
        scores.append(bool(citations) and citations <= evidence if has_answer else not citations)
    return sum(scores) / len(scores) if scores else 0.0


def mean_score(scores: list[bool]) -> float:
    """Return the mean of binary answer-quality scores, or zero for no examples."""
    return sum(scores) / len(scores) if scores else 0.0


def estimate_cost_usd(
    prompt_tokens: int,
    completion_tokens: int,
    input_rate_per_million: float | None,
    output_rate_per_million: float | None,
) -> float:
    """Estimate cost from token usage, treating unset provider rates as zero."""
    if input_rate_per_million is None or output_rate_per_million is None:
        return 0.0
    return (
        prompt_tokens * input_rate_per_million + completion_tokens * output_rate_per_million
    ) / 1_000_000
