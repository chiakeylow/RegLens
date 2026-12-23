import asyncio
from contextlib import asynccontextmanager
from typing import Annotated

from fastapi import Depends, FastAPI, HTTPException, Request
from openai import APIError, APITimeoutError

from src.api.schemas import AskRequest, AskResponse, Citation
from src.generation.answer import SYSTEM, build_user_prompt
from src.generation.llm import LLMClient
from src.retrieval.pipeline import retrieve


@asynccontextmanager
async def lifespan(app: FastAPI):
    app.state.llm = LLMClient()  # created once, reused for every request
    yield


app = FastAPI(title="RegLens", lifespan=lifespan)


def get_llm(request: Request) -> LLMClient:
    return request.app.state.llm


@app.get("/healthz")
async def healthz() -> dict[str, str]:
    return {"status": "ok"}  # does not call the LLM


@app.post("/ask", response_model=AskResponse)
async def ask(body: AskRequest, llm: Annotated[LLMClient, Depends(get_llm)]) -> AskResponse:
    # retrieve() is blocking (embedding, database, reranker), so run it in a worker thread
    hits = await asyncio.to_thread(retrieve, body.question, body.k)
    print(hits)
    try:
        result = await llm.complete(SYSTEM, build_user_prompt(body.question, hits))
    except APITimeoutError as exc:
        raise HTTPException(status_code=504, detail="The language model timed out") from exc
    except APIError as exc:
        raise HTTPException(status_code=502, detail="The language model request failed") from exc

    found = result.text.strip() != "NOT_FOUND"
    return AskResponse(
        answer=result.text if found else "Not found in the indexed documents.",
        found=found,
        citations=[Citation(doc_id=h["doc_id"], page=h["page"], score=h["score"]) for h in hits]
        if found
        else [],
        model=result.model,
        prompt_tokens=result.prompt_tokens,
        completion_tokens=result.completion_tokens,
        latency_s=result.latency_s,
    )
