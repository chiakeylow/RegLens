import pytest
import tiktoken

from src.config import ChunkStrategy
from src.ingest.chunk import chunk_pages, chunk_text, split_paragraphs

ENC = tiktoken.get_encoding("cl100k_base")
LONG = " ".join(f"word{i}" for i in range(500))  # plain text, many tokens


def test_empty_text_gives_no_chunks():
    assert chunk_text("") == []


def test_short_text_gives_one_chunk():
    assert chunk_text("Banks must report incidents.", size=500) == ["Banks must report incidents."]


def test_long_text_gives_several_chunks():
    assert len(chunk_text(LONG, size=50, overlap=10)) > 1


def test_no_chunk_is_larger_than_size():
    for chunk in chunk_text(LONG, size=50, overlap=10):
        assert len(ENC.encode(chunk)) <= 50


def test_neighbouring_chunks_overlap():
    chunks = chunk_text(LONG, size=50, overlap=10)
    first, second = ENC.encode(chunks[0]), ENC.encode(chunks[1])
    assert first[-10:] == second[:10]


def test_no_words_are_lost():
    chunks = chunk_text(LONG, size=50, overlap=10)
    found = set(" ".join(chunks).split())
    assert set(LONG.split()) <= found


def test_overlap_must_be_smaller_than_size():
    with pytest.raises(ValueError):
        chunk_text(LONG, size=50, overlap=50)


def test_chunk_pages_keeps_metadata():
    pages = [{"doc_id": "mas-fsm-n06", "page": 3, "text": LONG}]
    chunks = chunk_pages(pages)
    assert all(c["doc_id"] == "mas-fsm-n06" and c["page"] == 3 for c in chunks)
    assert chunks[0]["chunk_id"] == "mas-fsm-n06-p3-0"
    assert len({c["chunk_id"] for c in chunks}) == len(chunks)  # IDs are unique


TITLES = {"mas-fsm-n05": "Notice FSM-N05: Technology Risk Management (banks)"}


def test_chunk_pages_prefixes_doc_id_and_title_when_titles_given():
    pages = [{"doc_id": "mas-fsm-n05", "page": 3, "text": "Banks must report incidents."}]
    chunks = chunk_pages(pages, titles=TITLES)
    expected = "[mas-fsm-n05] Notice FSM-N05: Technology Risk Management (banks)\n"
    assert chunks[0]["text"] == expected + "Banks must report incidents."


def test_chunk_pages_has_no_prefix_without_titles():
    pages = [{"doc_id": "mas-fsm-n05", "page": 3, "text": "Banks must report incidents."}]
    assert chunk_pages(pages)[0]["text"] == "Banks must report incidents."


def test_prefixed_chunks_stay_within_size():
    pages = [{"doc_id": "mas-fsm-n05", "page": 3, "text": LONG}]
    chunks = chunk_pages(pages, titles=TITLES, size=50, overlap=10)
    assert all(len(ENC.encode(c["text"])) <= 50 for c in chunks)


NOTICE_PAGE = (
    "5.6 \n"
    "To avoid doubt, notwithstanding any reliance on a third party in accordance with \n"
    "paragraph 5.4, the bank remains responsible for its obligations. \n"
    "\n"
    "6. \n"
    "Requirements relating to Use of Sub-Contractor \n"
    "\n"
    "6.1 \n"
    "A bank must not allow a material service to be sub-contracted unless the \n"
    "arrangement does not involve any disclosure of customer information. \n"
)


@pytest.mark.parametrize(
    "line",
    ["6.1 ", "6. ", "12", "3.10.1 The board should approve", "3. Outsourcing Risk"],
)
def test_split_paragraphs_starts_new_piece_at_numbered_line(line):
    pieces = split_paragraphs(f"Intro text.\n{line}\nBody.\n")
    assert len(pieces) == 2
    assert pieces[1].startswith(line)


@pytest.mark.parametrize(
    "line",
    [
        "paragraph 5.4, the bank remains",
        "1 hour after discovery of the incident",
        "2024 annual report",
    ],
)
def test_split_paragraphs_ignores_numbers_that_are_not_paragraph_starts(line):
    assert len(split_paragraphs(f"Intro text.\n{line}\nBody.\n")) == 1


def test_paragraph_chunks_keep_separate_sections_apart():
    chunks = chunk_pages(
        [{"doc_id": "n658", "page": 8, "text": NOTICE_PAGE}],
        strategy=ChunkStrategy.PARAGRAPH,
        max_tokens=40,
    )
    subcontract = [c["text"] for c in chunks if "sub-contracted" in c["text"]]
    assert len(subcontract) == 1
    assert "third party" not in subcontract[0]


def test_paragraph_chunks_merge_small_paragraphs_up_to_max_tokens():
    chunks = chunk_pages(
        [{"doc_id": "n658", "page": 8, "text": NOTICE_PAGE}],
        strategy=ChunkStrategy.PARAGRAPH,
        max_tokens=500,
    )
    assert len(chunks) == 1


def test_paragraph_chunks_split_an_oversized_paragraph():
    text = "6.1 \n" + LONG
    chunks = chunk_pages(
        [{"doc_id": "d", "page": 1, "text": text}],
        strategy=ChunkStrategy.PARAGRAPH,
        max_tokens=60,
        overlap=10,
    )
    assert len(chunks) > 1
    assert all(len(ENC.encode(c["text"])) <= 60 for c in chunks)


def test_paragraph_chunks_with_title_stay_within_max_tokens():
    chunks = chunk_pages(
        [{"doc_id": "mas-fsm-n05", "page": 3, "text": NOTICE_PAGE + "6.2 \n" + LONG}],
        titles=TITLES,
        strategy=ChunkStrategy.PARAGRAPH,
        max_tokens=60,
        overlap=10,
    )
    assert all(c["text"].startswith("[mas-fsm-n05]") for c in chunks)
    assert all(len(ENC.encode(c["text"])) <= 60 for c in chunks)


def test_page_without_numbered_paragraphs_falls_back_to_fixed_size():
    page = [{"doc_id": "faq", "page": 1, "text": LONG}]
    paragraph = chunk_pages(page, strategy=ChunkStrategy.PARAGRAPH, max_tokens=60)
    fixed = chunk_pages(page, strategy=ChunkStrategy.FIXED)
    assert [c["text"] for c in paragraph] == [c["text"] for c in fixed]
