"""Split page text into chunks: fixed-size token windows or numbered paragraphs."""

import re

import tiktoken

from src.config import ChunkStrategy

_ENC = tiktoken.get_encoding("cl100k_base")

# A line that starts a numbered paragraph in MAS notices and guidelines:
#   "6.1"  or "6."  or "12"   alone on the line (number, then text on the next line)
#   "3.10.1 The board ..."    a dotted number followed by text
#   "3. Outsourcing Risk"     an integer with a dot followed by a capitalised word
# Numbers inside sentences ("paragraph 5.4", "1 hour after") do not match.
PARAGRAPH_START = re.compile(r"^\s*(?:\d+(?:\.\d+)*\.?\s*$|\d+(?:\.\d+)+\.?\s+\S|\d+\.\s+[A-Z])")


def count_tokens(text: str) -> int:
    return len(_ENC.encode(text))


def chunk_text(text: str, size: int = 500, overlap: int = 50) -> list[str]:
    tokens = _ENC.encode(text)
    chunks: list[str] = []
    step = size - overlap
    for start in range(0, len(tokens), step):
        chunks.append(_ENC.decode(tokens[start : start + size]))
        if start + size >= len(tokens):
            break
    return chunks


def split_paragraphs(text: str) -> list[str]:
    """Split text before every numbered-paragraph line; text before the first one is kept."""
    pieces: list[str] = []
    current: list[str] = []
    for line in text.splitlines(keepends=True):
        if current and PARAGRAPH_START.match(line):
            pieces.append("".join(current))
            current = []
        current.append(line)
    if current:
        pieces.append("".join(current))
    return [p for p in pieces if p.strip()]


def pack_paragraphs(paragraphs: list[str], max_tokens: int, overlap: int) -> list[str]:
    """Merge consecutive paragraphs up to max_tokens, so a heading stays with its first
    paragraph; split any paragraph that is too long on its own."""
    chunks: list[str] = []
    current = ""
    for para in paragraphs:
        if count_tokens(para) > max_tokens:
            if current:
                chunks.append(current)
                current = ""
            chunks.extend(chunk_text(para, max_tokens, overlap))
        elif current and count_tokens(current + para) > max_tokens:
            chunks.append(current)
            current = para
        else:
            current += para
    if current:
        chunks.append(current)
    return chunks


def chunk_page_text(
    text: str, strategy: ChunkStrategy, size: int, max_tokens: int, overlap: int
) -> list[str]:
    """Chunk one page's text (without header). Budgets exclude the header."""
    if strategy is ChunkStrategy.FIXED:
        return chunk_text(text, size, overlap)
    if not any(PARAGRAPH_START.match(line) for line in text.splitlines()):
        return chunk_text(text, size, overlap)  # no numbered structure, e.g. FAQ pages
    return pack_paragraphs(split_paragraphs(text), max_tokens, overlap)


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
    strategy: ChunkStrategy = ChunkStrategy.FIXED,
    max_tokens: int = 250,
) -> list[dict]:
    """Split pages into chunks with metadata. Chunks never cross a page boundary.

    Args:
        pages: [{"doc_id", "page", "text"}].
        titles: doc_id → title. When given, every chunk starts with a line naming its
            document, because header removal strips the document name from most pages.
            The header counts toward the token budgets.
        size: Maximum tokens per fixed-size chunk, header included. Also used by the
            paragraph strategy for pages without numbered paragraphs.
        overlap: Tokens shared by neighbouring fixed-size chunks.
        strategy: FIXED token windows, or PARAGRAPH: split at numbered paragraphs so one
            chunk covers one topic instead of a whole mixed page.
        max_tokens: Maximum tokens per paragraph chunk, header included.
    """
    out = []
    for page in pages:
        header = title_header(page["doc_id"], titles)
        header_tokens = count_tokens(header)
        pieces = chunk_page_text(
            page["text"], strategy, size - header_tokens, max_tokens - header_tokens, overlap
        )
        for i, piece in enumerate(pieces):
            out.append(
                {
                    "chunk_id": f"{page['doc_id']}-p{page['page']}-{i}",
                    "doc_id": page["doc_id"],
                    "page": page["page"],
                    "text": header + piece,
                }
            )
    return out
