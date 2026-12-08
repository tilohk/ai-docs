from functools import lru_cache

from pydantic_settings import BaseSettings, SettingsConfigDict


class Settings(BaseSettings):
    model_config = SettingsConfigDict(env_file=".env")

    storage_account_url: str
    storage_container: str = "documents"
    azure_openai_endpoint: str
    azure_openai_embedding_deployment: str = "text-embedding-3-small"


@lru_cache
def get_settings() -> Settings:
    return Settings()
