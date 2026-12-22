import asyncio

from src.generation.answer import SYSTEM, build_user_prompt
from src.generation.llm import LLMClient
from src.ingest.chunk import chunk_pages
from src.ingest.clean import remove_headers_footers
from src.ingest.file_utils import get_file_path, load_sources
from src.ingest.read import read_pdf
from src.retrieval.index import build_index, search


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

    build_index(chunked_pages)


async def ask(question: str) -> str:
    hits = search(question)
    user_prompt = build_user_prompt(question, hits)
    result = await LLMClient().complete(SYSTEM, user_prompt)
    return result.text


if __name__ == "__main__":
    print(asyncio.run(ask("where money go?")))
