from pathlib import Path

import yaml
from pydantic import BaseModel, HttpUrl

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


def get_file_path(source: Source, path: Path = PDF_DIR):
    return Path(path, source.filename)
