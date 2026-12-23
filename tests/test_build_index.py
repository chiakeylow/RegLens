from pathlib import Path

import pytest

from src.ingest import build_index
from src.ingest.build_index import missing_sources
from src.ingest.file_utils import Source


def make_source(source_id: str) -> Source:
    return Source(
        id=source_id,
        title=source_id,
        publisher="test",
        doc_type="guidelines",
        legally_binding=False,
        page_url="https://example.com/page",
        filename=f"{source_id}.pdf",
    )


def test_missing_sources_returns_only_sources_without_pdf(tmp_path: Path) -> None:
    present, absent = make_source("present"), make_source("absent")
    (tmp_path / present.filename).write_bytes(b"%PDF-")

    assert missing_sources([present, absent], tmp_path) == [absent]


def test_main_exits_with_error_when_a_pdf_is_missing(monkeypatch: pytest.MonkeyPatch) -> None:
    def raise_missing() -> None:
        raise FileNotFoundError("Missing PDFs: absent.pdf")

    monkeypatch.setattr(build_index, "build", raise_missing)

    with pytest.raises(SystemExit) as exit_info:
        build_index.main()

    assert exit_info.value.code == 1
