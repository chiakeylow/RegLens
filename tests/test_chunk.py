import pytest
import tiktoken

from src.ingest.chunk import chunk_pages, chunk_text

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
