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


def chunk_pages(pages: list[dict]) -> list[dict]:
    """pages: [{"doc_id", "page", "text"}] → chunks with metadata."""
    out = []
    for page in pages:
        for i, piece in enumerate(chunk_text(page["text"])):
            out.append(
                {
                    "chunk_id": f"{page['doc_id']}-p{page['page']}-{i}",
                    "doc_id": page["doc_id"],
                    "page": page["page"],
                    "text": piece,
                }
            )
    return out
