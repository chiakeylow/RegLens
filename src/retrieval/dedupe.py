"""Keep one chunk per page in ranked results."""


def dedupe_by_page(hits: list[dict], k: int) -> list[dict]:
    """Return up to k hits, keeping only the highest-ranked chunk of each (doc_id, page).

    Paragraph chunking puts several chunks of one page in the results; without this, they
    take several of the k slots and push other pages out. Hits must already be ranked.
    """
    seen: set[tuple[str, int]] = set()
    kept: list[dict] = []
    for hit in hits:
        page = (hit["doc_id"], hit["page"])
        if page in seen:
            continue
        seen.add(page)
        kept.append(hit)
        if len(kept) == k:
            break
    return kept
