from functools import lru_cache
from pydantic_settings import BaseSettings, SettingsConfigDict


class Settings(BaseSettings):
    app_name: str = "duri-ai"
    app_env: str = "local"
    api_prefix: str = "/api/v1"
    spring_api_base_url: str = "http://localhost:8080"
    spring_internal_api_key: str = "change-me"

    model_config = SettingsConfigDict(
        env_file=".env",
        env_file_encoding="utf-8",
        extra="ignore",
    )


@lru_cache
def get_settings() -> Settings:
    return Settings()
