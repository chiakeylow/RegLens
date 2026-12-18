from pathlib import Path

import pymupdf
from pydantic import BaseModel

PROJECT_ROOT = Path(__file__).resolve().parents[2]


class PdfPage(BaseModel):
    doc_id: str
    page: int
    text: str


def read_pdf(file_path: Path, doc_id: str) -> list[dict]:
    """Read one PDF into a list of {"doc_id", "page", "text"} dicts."""
    pages: list[dict] = []
    with pymupdf.open(file_path) as pdf:
        for number, page in enumerate(pdf, start=1):
            pages.append(
                {
                    "doc_id": doc_id,
                    "page": number,  # 1-based, matches what you see in a PDF viewer
                    "text": page.get_text(),
                }
            )
    return pages
