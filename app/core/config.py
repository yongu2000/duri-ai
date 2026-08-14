from functools import lru_cache
from pydantic_settings import BaseSettings, SettingsConfigDict


class Settings(BaseSettings):
    app_name: str = "duri-ai"
    app_env: str = "local"
    api_prefix: str = "/api/v1"
    duri_internal_api_key: str
    enable_llm_recommendation_parser: bool = False
    llm_provider: str = "openai"
    openai_api_key: str | None = None
    llm_api_key: str | None = None
    recommendation_parser_model: str | None = None
    place_feature_model: str = "gpt-4o-mini"
    place_feature_temperature: float = 0.0
    place_feature_timeout_seconds: float = 30.0
    place_feature_max_reviews: int = 100
    place_feature_max_comment_length: int = 2000
    internal_api_key: str | None = None
    internal_api_auth_enabled: bool = True
    place_provider: str = "mock"
    spring_internal_base_url: str = "http://localhost:8080"
    spring_internal_api_key: str | None = None
    spring_place_recommend_path: str = "/internal/ai/places/recommend"
    spring_internal_timeout_seconds: float = 5.0

    model_config = SettingsConfigDict(
        env_file=".env",
        env_file_encoding="utf-8",
        extra="ignore",
    )


@lru_cache
def get_settings() -> Settings:
    return Settings()
