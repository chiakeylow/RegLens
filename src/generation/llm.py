"""Call DeepSeek through its OpenAI-compatible API."""

import time
from dataclasses import dataclass

from openai import AsyncOpenAI

from src.config import PROVIDERS, Settings, get_settings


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
        profile = PROVIDERS.get(self.settings.llm_provider)
        if profile is None:
            raise ValueError(f"Unsupported LLM provider: {self.settings.llm_provider}")

        api_key = (
            self.settings.provider_api_keys.get(profile.key_field)
            if profile.key_field
            else "ollama"
        )
        if profile.key_field and not api_key:
            raise ValueError(f"Missing API key for provider: {self.settings.llm_provider}")
        model = self.settings.llm_model or profile.default_model
        if model is None:
            raise ValueError(f"No model configured for provider: {self.settings.llm_provider}")

        self._model = model
        self._extra_body = profile.extra_body
        self._client = AsyncOpenAI(
            api_key=api_key,
            base_url=profile.base_url,
            timeout=self.settings.llm_timeout_s,
            max_retries=self.settings.llm_max_retries,  # retries on timeouts and 429/5xx
        )

    @property
    def model(self) -> str:
        """Return the configured model name for eval metadata."""
        return self._model

    async def complete(self, system: str, user: str) -> LLMResult:
        start = time.perf_counter()
        response = await self._client.chat.completions.create(
            model=self._model,
            messages=[
                {"role": "system", "content": system},
                {"role": "user", "content": user},
            ],
            temperature=self.settings.llm_temperature,
            extra_body=self._extra_body,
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
