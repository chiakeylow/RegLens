from fastapi.testclient import TestClient

from src.api import main
from src.api.main import app, get_llm
from src.generation.llm import LLMResult


class FakeLLM:
    def __init__(self, text: str) -> None:
        self.text = text

    async def complete(self, system: str, user: str) -> LLMResult:
        return LLMResult(self.text, "fake", 10, 5, 0.1)


HITS = [{"doc_id": "mas-fsm-n06", "page": 2, "text": "...", "score": 0.9}]


def make_client(monkeypatch, llm_text: str) -> TestClient:
    monkeypatch.setattr(main, "retrieve", lambda q, k: HITS)
    app.dependency_overrides[get_llm] = lambda: FakeLLM(llm_text)
    return TestClient(app)  # no "with": the real LLMClient is never created


def test_answer_has_citations(monkeypatch):
    r = make_client(monkeypatch, "Banks must ... [mas-fsm-n06 p.2]").post(
        "/ask", json={"question": "What is required?"}
    )
    assert r.status_code == 200
    assert r.json()["found"] is True
    assert r.json()["citations"][0]["page"] == 2


def test_not_found_has_no_citations(monkeypatch):
    r = make_client(monkeypatch, "NOT_FOUND").post("/ask", json={"question": "Anything?"})
    assert r.json()["found"] is False
    assert r.json()["citations"] == []


def test_empty_question_is_rejected(monkeypatch):
    assert make_client(monkeypatch, "x").post("/ask", json={"question": ""}).status_code == 422
