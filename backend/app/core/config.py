from functools import lru_cache

from pydantic_settings import BaseSettings, SettingsConfigDict


class Settings(BaseSettings):
    """Configuración 100% por variables de entorno (12-factor)."""

    model_config = SettingsConfigDict(env_file=".env", extra="ignore")

    app_name: str = "Poker Diario"
    api_v1_prefix: str = "/api/v1"
    database_url: str = "postgresql+psycopg://poker:poker@db:5432/poker"
    cors_origins: list[str] = ["http://localhost:5173"]

    # Auth / JWT
    jwt_secret: str = "dev-secret-change-me"
    jwt_algorithm: str = "HS256"
    access_token_expire_minutes: int = 30
    refresh_token_expire_days: int = 30

    # Seed del primer admin (solo si ambos están definidos)
    first_admin_email: str | None = None
    first_admin_password: str | None = None


@lru_cache
def get_settings() -> Settings:
    return Settings()
