from functools import lru_cache

from pydantic_settings import BaseSettings, SettingsConfigDict


class Settings(BaseSettings):
    """Configuración 100% por variables de entorno (12-factor)."""

    model_config = SettingsConfigDict(env_file=".env", extra="ignore")

    app_name: str = "Poker Diario"
    api_v1_prefix: str = "/api/v1"
    database_url: str = "postgresql+psycopg://poker:poker@db:5432/poker"
    cors_origins: list[str] = ["http://localhost:5173"]


@lru_cache
def get_settings() -> Settings:
    return Settings()
