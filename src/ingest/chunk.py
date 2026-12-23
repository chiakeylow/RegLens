"""Split page text into fixed-size token chunks."""

import tiktoken

_ENC = tiktoken.get_encoding("cl100k_base")


def chunk_text(text: str, size: int = 500, overlap: int = 50) -> list[str]:
    tokens = _ENC.encode(text)
    chunks: list[str] = []
    step = size - overlap
    for start in range(0, len(tokens), step):
        chunks.append(_ENC.decode(tokens[start : start + size]))
        if start + size >= len(tokens):
            break
    return chunks


def title_header(doc_id: str, titles: dict[str, str] | None) -> str:
    """Return the line that names a chunk's document, or "" when titles are off."""
    if titles is None:
        return ""
    return f"[{doc_id}] {titles[doc_id]}\n"


def chunk_pages(
    pages: list[dict],
    titles: dict[str, str] | None = None,
    size: int = 500,
    overlap: int = 50,
) -> list[dict]:
    """Split pages into chunks with metadata.

    Args:
        pages: [{"doc_id", "page", "text"}].
        titles: doc_id → title. When given, every chunk starts with a line naming its
            document, because header removal strips the document name from most pages.
            The header counts toward `size`, so chunks stay the same size.
        size: Maximum tokens per chunk, header included.
        overlap: Tokens shared by neighbouring chunks.
    """
    out = []
    for page in pages:
        header = title_header(page["doc_id"], titles)
        body_size = size - len(_ENC.encode(header))
        for i, piece in enumerate(chunk_text(page["text"], body_size, overlap)):
            out.append(
                {
                    "chunk_id": f"{page['doc_id']}-p{page['page']}-{i}",
                    "doc_id": page["doc_id"],
                    "page": page["page"],
                    "text": header + piece,
                }
            )
    return out
