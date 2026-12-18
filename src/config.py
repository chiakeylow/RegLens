from pydantic import BaseModel
from pydantic_settings import BaseSettings, SettingsConfigDict


class ProviderProfile(BaseModel):
    base_url: str
    key_field: str | None          # name of the key in Settings; None = no key needed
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
    "qwen_hosted": ProviderProfile(   # Alibaba Cloud Model Studio; check the base URL for your region
        base_url="https://dashscope-intl.aliyuncs.com/compatible-mode/v1",
        key_field="dashscope_api_key",
    ),
    "ollama": ProviderProfile(        # local Qwen, no key needed
        base_url="http://localhost:11434/v1",
        key_field=None,
    ),
}


class Settings(BaseSettings):
    model_config = SettingsConfigDict(env_file=".env", extra="ignore")

    llm_provider: str = "deepseek"
    llm_model: str | None = None          # overrides the profile's default model
    llm_temperature: float = 0.0
    llm_timeout_s: float = 60.0
    llm_max_retries: int = 3

    deepseek_api_key: str | None = None
    openai_api_key: str | None = None
    dashscope_api_key: str | None = None


def get_settings() -> Settings:
    return Settings()