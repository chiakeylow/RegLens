from ingest.clean import remove_headers_footers
from ingest.file_utils import get_file_path, load_sources
from ingest.read import read_pdf
from ingest.chunk import chunk_pages
from retrieval.index import build_index, search


def build():
    all_pages: list[dict] = []
    for source in load_sources():
        file_path = get_file_path(source)
        if not file_path.exists():
            continue
        raw_pages = read_pdf(file_path, source.id)

        cleaned_pages = remove_headers_footers(raw_pages)
        all_pages.extend(cleaned_pages)

    chunked_pages = chunk_pages(all_pages)

    index = build_index(chunked_pages)

if __name__ == "__main__":

    # build()
    # result = search("robust practices")
    # for r in result:
    #     print(r)
    #     print("\n")


    for hit in search("What must banks do about cyber hygiene?"):
        print(hit["doc_id"], hit["page"], round(hit["score"], 2))
        print(hit["text"][:200], "\n")
    