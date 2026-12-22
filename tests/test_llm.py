from types import SimpleNamespace

import pytest

from src.config import Settings
from src.generation.llm import LLMClient


class FakeCompletions:
    async def create(self, **kwargs):
        msg = SimpleNamespace(content="hello")
        usage = SimpleNamespace(prompt_tokens=10, completion_tokens=2)
        return SimpleNamespace(choices=[SimpleNamespace(message=msg)], usage=usage, model="fake")


@pytest.mark.asyncio
async def test_complete_returns_text_and_usage():
    client = LLMClient(Settings(deepseek_api_key="test"))
    client._client = SimpleNamespace(chat=SimpleNamespace(completions=FakeCompletions()))
    result = await client.complete("sys", "hi")
    assert result.text == "hello" and result.prompt_tokens == 10
