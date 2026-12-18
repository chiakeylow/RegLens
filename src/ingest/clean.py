"""Remove repeated headers and footers from parsed pages."""

import re
from collections import Counter


def _normalise(line: str) -> str:
    return re.sub(r"\d+", "#", line.strip().lower())


def find_repeated_lines(
    page_texts: list[str], edge_lines: int = 3, min_share: float = 0.5
) -> set[str]:
    """Return normalised lines that appear near the edge of at least min_share of pages."""
    counts: Counter[str] = Counter()
    for text in page_texts:
        lines = [l for l in text.splitlines() if l.strip()]
        edges = lines[:edge_lines] + lines[-edge_lines:]
        counts.update({_normalise(l) for l in edges})  # set: count once per page
    threshold = max(2, int(len(page_texts) * min_share))
    return {line for line, n in counts.items() if n >= threshold}


def remove_headers_footers(
    pages: list[dict], edge_lines: int = 3, min_share: float = 0.5
) -> list[dict]:
    """pages: [{"doc_id", "page", "text"}] for ONE document."""
    repeated = find_repeated_lines([p["text"] for p in pages], edge_lines, min_share)
    cleaned = []
    for p in pages:
        lines = p["text"].splitlines()
        keep = []
        for i, line in enumerate(lines):
            at_edge = i < edge_lines or i >= len(lines) - edge_lines
            if at_edge and _normalise(line) in repeated:
                continue
            keep.append(line)
        cleaned.append({**p, "text": "\n".join(keep)})
    return cleaned
