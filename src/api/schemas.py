from pydantic import BaseModel, Field


class AskRequest(BaseModel):
    question: str = Field(min_length=3, max_length=500)
    k: int = Field(default=5, ge=1, le=10)


class Citation(BaseModel):
    doc_id: str
    page: int
    score: float


class AskResponse(BaseModel):
    answer: str
    found: bool                 # False when the model says NOT_FOUND
    citations: list[Citation]
    model: str
    prompt_tokens: int
    completion_tokens: int
    latency_s: float