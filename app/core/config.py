from functools import lru_cache
from pydantic_settings import BaseSettings, SettingsConfigDict


class Settings(BaseSettings):
    app_name: str = "duri-ai"
    app_env: str = "local"
    api_prefix: str = "/api/v1"
    duri_internal_api_key: str
    enable_debug_response: bool = False
    enable_llm_text_to_sql: bool = False
    llm_provider: str = "openai"
    openai_api_key: str | None = None
    text_to_sql_model: str = "gpt-5-nano"
    read_only_database_url: str | None = None
    read_only_query_timeout_seconds: int = 10

    model_config = SettingsConfigDict(
        env_file=".env",
        env_file_encoding="utf-8",
        extra="ignore",
    )


@lru_cache
def get_settings() -> Settings:
    return Settings()
