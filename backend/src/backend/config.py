from functools import lru_cache

from pydantic_settings import BaseSettings, SettingsConfigDict


class Settings(BaseSettings):
    model_config = SettingsConfigDict(env_file=".env")

    storage_account_url: str
    storage_container: str = "documents"
    audit_container: str = "audit"
    azure_openai_endpoint: str
    azure_openai_embedding_deployment: str = "text-embedding-3-small"
    azure_openai_chat_deployment: str = "gpt-4.1-mini"
    search_endpoint: str
    search_index_name: str = "chunks"
    chat_requests_per_10_minutes: int = 20
    uploads_per_hour: int = 10


@lru_cache
def get_settings() -> Settings:
    return Settings()
