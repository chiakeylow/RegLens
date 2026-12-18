"""Call DeepSeek through its OpenAI-compatible API."""

import time
from dataclasses import dataclass

from openai import AsyncOpenAI

from config import Settings, get_settings


@dataclass(frozen=True, slots=True)
class LLMResult:
    text: str
    model: str
    prompt_tokens: int
    completion_tokens: int
    latency_s: float


class LLMClient:
    def __init__(self, settings: Settings | None = None) -> None:
        self.settings = settings or get_settings()
        self._client = AsyncOpenAI(
            api_key=self.settings.deepseek_api_key,
            base_url=self.settings.deepseek_base_url,
            timeout=self.settings.llm_timeout_s,
            max_retries=self.settings.llm_max_retries,  # retries on timeouts and 429/5xx
        )

    async def complete(self, system: str, user: str) -> LLMResult:
        extra = {}
        if self.settings.llm_thinking:
            extra["extra_body"] = {"thinking": {"type": self.settings.llm_thinking}}

        start = time.perf_counter()
        response = await self._client.chat.completions.create(
            model=self.settings.llm_model,
            messages=[
                {"role": "system", "content": system},
                {"role": "user", "content": user},
            ],
            temperature=self.settings.llm_temperature,
            **extra,
        )
        latency = time.perf_counter() - start

        usage = response.usage
        return LLMResult(
            text=response.choices[0].message.content or "",
            model=response.model,
            prompt_tokens=usage.prompt_tokens if usage else 0,
            completion_tokens=usage.completion_tokens if usage else 0,
            latency_s=latency,
        )