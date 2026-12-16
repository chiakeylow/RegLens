"""Download the source PDFs listed in data/raw/sources.yaml."""

import hashlib
import logging
from pathlib import Path

import httpx
import yaml
from pydantic import BaseModel, HttpUrl

logger = logging.getLogger(__name__)

RAW_DIR = Path("data/raw")
PDF_DIR = RAW_DIR / "pdfs"

class Source(BaseModel):
    id: str
    title: str
    publisher: str
    doc_type: str
    legally_binding: bool
    version_date: str | None = None
    page_url: HttpUrl
    pdf_url: HttpUrl | None = None
    pdf_url_note: str | None = None
    filename: str
    sha256: str | None = None


def load_sources(path: Path = RAW_DIR / "sources.yaml") -> list[Source]:
    data = yaml.safe_load(path.read_text())
    return [Source(**item) for item in data["documents"]]


def sha256_of(path: Path) -> str:
    return hashlib.sha256(path.read_bytes()).hexdigest()

def download(source: Source, client: httpx.Client) -> None:
    target = PDF_DIR / source.filename
    if target.exists():
        logger.info("Skipping %s (already downloaded)", source.id)
        return
    if source.pdf_url is None:
        logger.warning(
            "Manual download needed for %s: save from %s as %s",
            source.id, source.page_url, target,
        )
        return
    response = client.get(str(source.pdf_url), follow_redirects=True, timeout=60)
    response.raise_for_status()
    target.write_bytes(response.content)
    digest = sha256_of(target)
    logger.info("Downloaded %s sha256=%s", source.id, digest)
    if source.sha256 and source.sha256 != digest:
        logger.warning("Checksum changed for %s: document may have been updated", source.id)


def main() -> None:
    logging.basicConfig(level=logging.INFO)
    PDF_DIR.mkdir(parents=True, exist_ok=True)
    with httpx.Client() as client:
        for source in load_sources():
            download(source, client)


if __name__ == "__main__":
    main()
