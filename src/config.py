from enum import StrEnum

from pydantic import BaseModel
from pydantic_settings import BaseSettings, SettingsConfigDict


class ChunkStrategy(StrEnum):
    FIXED = "fixed"  # fixed-size token windows within each page (v0-v2)
    PARAGRAPH = "paragraph"  # split at numbered paragraphs, then pack up to max tokens (v3)


class ProviderProfile(BaseModel):
    base_url: str
    key_field: str | None  # name of the key in Settings; None = no key needed
    default_model: str | None = None
    extra_body: dict | None = None  # provider-specific options


PROVIDERS: dict[str, ProviderProfile] = {
    "deepseek": ProviderProfile(
        base_url="https://api.deepseek.com",
        key_field="deepseek_api_key",
        default_model="deepseek-flash",
        extra_body={"thinking": {"type": "disabled"}},
    ),
    "openai": ProviderProfile(
        base_url="https://api.openai.com/v1",
        key_field="openai_api_key",
    ),
    "qwen_hosted": ProviderProfile(  # Alibaba Cloud Model Studio; check the base URL for your region
        base_url="https://dashscope-intl.aliyuncs.com/compatible-mode/v1",
        key_field="dashscope_api_key",
    ),
    "ollama": ProviderProfile(  # local Qwen, no key needed
        base_url="http://localhost:11434/v1",
        key_field=None,
        # Qwen3.x thinks by default; on CPU that multiplies latency for no grounding benefit.
        extra_body={"reasoning_effort": "none"},
    ),
}


class Settings(BaseSettings):
    model_config = SettingsConfigDict(env_file=".env", extra="ignore")

    llm_provider: str = "deepseek"
    llm_model: str | None = None  # overrides the profile's default model
    llm_temperature: float = 0.0
    llm_timeout_s: float = 60.0
    llm_max_retries: int = 3
    llm_input_cost_per_million_usd: float | None = None
    llm_output_cost_per_million_usd: float | None = None

    # Index experiments: change these with a new collection name and an eval entry.
    chroma_collection: str = "reglens_v3"
    chunk_title_prefix: bool = True  # v1: start every chunk with "[doc_id] title"
    chunk_strategy: ChunkStrategy = ChunkStrategy.PARAGRAPH  # v3: split at numbered paragraphs
    chunk_max_tokens: int = 250  # paragraph strategy only; fixed strategy uses 500

    # Search experiments: these change ranking only, so no index rebuild is needed.
    rerank_enabled: bool = True  # v2: re-order vector candidates with a cross-encoder
    rerank_model: str = "BAAI/bge-reranker-base"
    rerank_candidates: int = 20  # vector hits fetched before reranking/de-duplicating to k
    dedupe_pages: bool = True  # v4: keep only the best chunk of each page in the top k

    deepseek_api_key: str | None = None
    openai_api_key: str | None = None
    dashscope_api_key: str | None = None

    @property
    def provider_api_keys(self) -> dict[str, str | None]:
        """Return API keys indexed by their provider profile field names."""
        return {
            "deepseek_api_key": self.deepseek_api_key,
            "openai_api_key": self.openai_api_key,
            "dashscope_api_key": self.dashscope_api_key,
        }


def get_settings() -> Settings:
    return Settings()
