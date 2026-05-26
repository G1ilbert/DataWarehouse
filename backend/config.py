"""Backend settings — read from environment via Pydantic Settings.

`DATABASE_URL` is normalized for whichever provider sets it:
  - Railway:   postgresql://...           → postgresql+asyncpg://...
  - Heroku:    postgres://...             → postgresql+asyncpg://...
  - explicit:  postgresql+asyncpg://...   → unchanged
"""
from __future__ import annotations

from pydantic import field_validator
from pydantic_settings import BaseSettings, SettingsConfigDict


class Settings(BaseSettings):
    model_config = SettingsConfigDict(env_file=".env", extra="ignore")

    # PostgreSQL OLTP
    database_url: str = (
        "postgresql+asyncpg://bearhouse:bearhouse@localhost:5432/bearhouse_oltp"
    )
    db_pool_size: int = 10
    db_max_overflow: int = 20
    db_echo: bool = False

    # API
    api_title: str = "Bearhouse POS API"
    api_version: str = "0.1.0"
    cors_origins: list[str] = [
        "http://localhost:3000",
        "http://localhost:5173",
    ]
    port: int = 8000   # Railway injects $PORT

    @field_validator("database_url", mode="after")
    @classmethod
    def _normalize_db_url(cls, v: str) -> str:
        # Heroku-style: postgres:// → postgresql://
        if v.startswith("postgres://"):
            v = "postgresql://" + v[len("postgres://"):]
        # ensure async driver
        if v.startswith("postgresql://") and "+asyncpg" not in v:
            v = "postgresql+asyncpg://" + v[len("postgresql://"):]
        return v


settings = Settings()
