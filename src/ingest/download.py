"""Download the source PDFs listed in data/raw/sources.yaml."""

import hashlib
import logging
import random
import re
import time
from pathlib import Path

import httpx
import yaml
from pydantic import BaseModel, HttpUrl

logger = logging.getLogger(__name__)

RAW_DIR = Path("data/raw")
PDF_DIR = RAW_DIR / "pdfs"
MAX_ATTEMPTS = 3
PDF_HEADER = b"%PDF-"
PDF_EOF = b"%%EOF"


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


def is_pdf(content: bytes) -> bool:
    """Reject HTML error pages and incomplete responses saved with a PDF extension."""
    return content.startswith(PDF_HEADER) and PDF_EOF in content[-1024:]


def page_count(content: bytes) -> int:
    """Count uncompressed page objects in a PDF for the source download summary."""
    return len(re.findall(rb"/Type\s*/Page(?!s)\b", content))


def print_summary(source: Source, content: bytes, path: Path) -> str:
    digest = sha256_of(path)
    pages = page_count(content)
    page_text = str(pages) if pages else "unknown"
    print(f"{source.id}\tPages: {page_text}\tSHA-256: {digest}")
    return digest


def download(source: Source, client: httpx.Client) -> None:
    target = PDF_DIR / source.filename
    if target.exists() and is_pdf(target.read_bytes()):
        print_summary(source, target.read_bytes(), target)
        return
    if source.pdf_url is None:
        logger.error(
            "No direct PDF URL for %s; download manually from %s", source.id, source.page_url
        )
        return

    for attempt in range(1, MAX_ATTEMPTS + 1):
        try:
            response = client.get(
                str(source.pdf_url),
                follow_redirects=True,
                timeout=60,
                headers={
                    "Accept": "application/pdf,application/octet-stream;q=0.9,*/*;q=0.8",
                    "User-Agent": "Mozilla/5.0 (compatible; RegLens source downloader)",
                },
            )
            response.raise_for_status()
        except httpx.HTTPError as error:
            logger.warning(
                "Download attempt %d/%d failed for %s: %s",
                attempt,
                MAX_ATTEMPTS,
                source.id,
                error,
            )
        else:
            if not is_pdf(response.content):
                logger.warning(
                    "Download attempt %d/%d for %s was not a complete PDF",
                    attempt,
                    MAX_ATTEMPTS,
                    source.id,
                )
                if attempt < MAX_ATTEMPTS:
                    time.sleep(2 ** (attempt - 1) + random.random())
                    continue
                logger.error("Leaving invalid response for %s unsaved", source.id)
                return
            target.parent.mkdir(parents=True, exist_ok=True)
            temporary = target.with_suffix(target.suffix + ".part")
            temporary.write_bytes(response.content)
            temporary.replace(target)
            digest = print_summary(source, response.content, target)
            if source.sha256 and source.sha256 != digest:
                logger.warning("Checksum changed for %s: document may have been updated", source.id)
            return
        if attempt < MAX_ATTEMPTS:
            time.sleep(2 ** (attempt - 1) + random.random())
    logger.error("Failed to download %s after %d attempts", source.id, MAX_ATTEMPTS)


def main() -> None:
    logging.basicConfig(level=logging.INFO)
    PDF_DIR.mkdir(parents=True, exist_ok=True)
    with httpx.Client() as client:
        for source in load_sources():
            download(source, client)
    invalid = [
        source.filename
        for source in load_sources()
        if not (PDF_DIR / source.filename).is_file()
        or not is_pdf((PDF_DIR / source.filename).read_bytes())
    ]
    if invalid:
        logger.error("Missing or invalid PDFs: %s", ", ".join(invalid))
        raise SystemExit(1)


if __name__ == "__main__":
    main()
