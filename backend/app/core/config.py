import secrets
from decimal import Decimal
from pathlib import Path
from typing import Literal

from pydantic import Field, field_validator
from pydantic_settings import BaseSettings, SettingsConfigDict

PROJECT_ROOT = Path(__file__).resolve().parents[3]


def _normalize_pg_url(url: str) -> str:
    cleaned = url.strip()
    if cleaned.startswith("postgres://"):
        return "postgresql+psycopg://" + cleaned[len("postgres://") :]
    if cleaned.startswith("postgresql://"):
        return "postgresql+psycopg://" + cleaned[len("postgresql://") :]
    return cleaned


class Settings(BaseSettings):
    model_config = SettingsConfigDict(
        env_file=(str(PROJECT_ROOT / ".env"), ".env"),
        env_file_encoding="utf-8",
        extra="ignore",
    )

    app_env: Literal["development", "test", "production"] = "development"
    app_debug: bool = False
    allowed_origins: str = "http://localhost:5173,https://localhost"
    frontend_dist_dir: str = ""

    database_url: str = "postgresql+psycopg://postgres:postgres@localhost:5432/vetassist"
    database_migration_url: str | None = None

    @field_validator("database_url", mode="before")
    @classmethod
    def normalize_database_url(cls, v: str) -> str:
        return _normalize_pg_url(str(v))

    @field_validator("database_migration_url", mode="before")
    @classmethod
    def normalize_migration_url(cls, v: str | None) -> str | None:
        return _normalize_pg_url(v) if v else None
    postgres_app_user: str = "vetassist_app"
    postgres_app_password: str = ""

    jwt_secret_key: str = Field(default_factory=lambda: secrets.token_hex(32))
    jwt_access_expire_minutes: int = 15
    jwt_refresh_expire_hours: int = 8
    cookie_secure: bool = False
    pgcrypto_key: str = Field(default_factory=lambda: secrets.token_hex(32))

    seed_admin_email: str = "admin@vetassist.cl"
    seed_admin_name: str = "Administrador VetAssist"
    seed_admin_password: str = ""
    seed_demo_email: str = "dra.sofia@vetassist.cl"
    seed_demo_name: str = "Dra. Sofía Morales"
    seed_demo_perfil: Literal["veterinario", "enfermero"] = "veterinario"
    seed_demo_password: str = ""

    ai_provider_mode: Literal["mock", "gemini", "openai_gemini"] = "mock"
    embedding_model_name: str = "gemini-embedding-001-1536"
    rag_similarity_threshold: Decimal = Decimal("0.75")
    rag_top_k: int = 5
    gemini_api_key: str = ""
    gemini_generation_model: str = "gemini-flash-lite-latest"
    gemini_embedding_model: str = "gemini-embedding-001"
    openai_api_key: str = ""
    openai_embedding_model: str = "text-embedding-3-small"

    @property
    def cors_origins(self) -> list[str]:
        return [o.strip() for o in self.allowed_origins.split(",") if o.strip()]


settings = Settings()
