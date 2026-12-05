"""Settings, read from environment variables (see .env.example at the repo root)."""

from functools import lru_cache

from pydantic import Field
from pydantic_settings import BaseSettings, SettingsConfigDict


class Settings(BaseSettings):
    model_config = SettingsConfigDict(env_file=(".env", "../.env"), extra="ignore")

    app_env: str = Field(default="development", description="development | test | production")
    # CORS: only the web app may call the API from a browser. Comma-separated.
    web_origins: str = "http://localhost:3000"
    database_url: str = "sqlite:///./data/dev.db"
    # slowapi limit string applied to every route by default.
    rate_limit_default: str = "120/minute"

    @property
    def cors_origins(self) -> list[str]:
        return [o.strip().rstrip("/") for o in self.web_origins.split(",") if o.strip()]


@lru_cache
def get_settings() -> Settings:
    return Settings()
