"""Build the vector index from the downloaded PDFs in data/raw/pdfs."""

import logging
from pathlib import Path

from src.config import get_settings

from .chunk import chunk_pages
from .clean import remove_headers_footers
from .file_utils import PDF_DIR, Source, get_file_path, load_sources
from .read import read_pdf

logger = logging.getLogger(__name__)


def missing_sources(sources: list[Source], pdf_dir: Path = PDF_DIR) -> list[Source]:
    """Return sources whose PDF has not been downloaded, so the index is never built partially."""
    return [source for source in sources if not get_file_path(source, pdf_dir).is_file()]


def build() -> None:
    """Parse, clean and chunk every source PDF, then rebuild the vector collection.

    Raises:
        FileNotFoundError: If any source PDF is missing.
    """
    sources = load_sources()
    missing = missing_sources(sources)
    if missing:
        names = ", ".join(source.filename for source in missing)
        raise FileNotFoundError(
            f"Missing PDFs: {names}. Run `uv run python -m src.ingest.download` first."
        )

    # Imported here because importing the module loads the embedding model; fail fast first.
    from src.retrieval.index import build_index

    all_pages: list[dict] = []
    for source in sources:
        raw_pages = read_pdf(get_file_path(source), source.id)
        all_pages.extend(remove_headers_footers(raw_pages))

    settings = get_settings()
    titles = {s.id: s.title for s in sources} if settings.chunk_title_prefix else None
    chunks = chunk_pages(
        all_pages,
        titles=titles,
        strategy=settings.chunk_strategy,
        max_tokens=settings.chunk_max_tokens,
    )
    build_index(chunks)
    logger.info(
        "Indexed %d chunks from %d documents into %s (title prefix: %s, strategy: %s)",
        len(chunks),
        len(sources),
        settings.chroma_collection,
        settings.chunk_title_prefix,
        settings.chunk_strategy,
    )


def main() -> None:
    logging.basicConfig(level=logging.INFO)
    try:
        build()
    except FileNotFoundError as error:
        logger.error("%s", error)
        raise SystemExit(1) from error


if __name__ == "__main__":
    main()
