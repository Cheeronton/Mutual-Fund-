"""Settings, read from environment variables (see .env.example at the repo root)."""

from functools import lru_cache
from pathlib import Path

from pydantic import Field
from pydantic_settings import BaseSettings, SettingsConfigDict

API_DIR = Path(__file__).resolve().parent.parent
DEFAULT_SQLITE = f"sqlite:///{(API_DIR / 'data' / 'dev.db').as_posix()}"


class Settings(BaseSettings):
    model_config = SettingsConfigDict(env_file=(".env", "../.env"), extra="ignore")

    app_env: str = Field(default="development", description="development | test | production")
    # CORS: only the web app may call the API from a browser. Comma-separated.
    web_origins: str = "http://localhost:3000"
    # Local default: SQLite at api/data/dev.db, wherever the process starts from.
    database_url: str = DEFAULT_SQLITE
    # Outbound requests to data sources identify themselves with this User-Agent.
    source_user_agent: str = "OverlapTracker/0.1 (educational mutual fund overlap tool)"
    mfapi_base_url: str = "https://api.mfapi.in"
    # slowapi limit string applied to every route by default.
    rate_limit_default: str = "120/minute"

    @property
    def cors_origins(self) -> list[str]:
        return [o.strip().rstrip("/") for o in self.web_origins.split(",") if o.strip()]


@lru_cache
def get_settings() -> Settings:
    return Settings()
