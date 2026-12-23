import asyncio

from src.generation.answer import SYSTEM, build_user_prompt
from src.generation.llm import LLMClient
from src.retrieval.index import search


async def ask(question: str) -> str:
    hits = search(question)
    user_prompt = build_user_prompt(question, hits)
    result = await LLMClient().complete(SYSTEM, user_prompt)
    return result.text


if __name__ == "__main__":
    print(asyncio.run(ask("where money go?")))
