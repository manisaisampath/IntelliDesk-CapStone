"""Application settings used by backend infrastructure."""

import secrets

from pydantic import Field, model_validator
from pydantic_settings import BaseSettings, SettingsConfigDict


class Settings(BaseSettings):
    """Environment-backed application settings."""

    database_url: str = "sqlite+aiosqlite:///./data/intellidesk.db"
    jwt_secret_key: str = "development-only-change-this-secret"
    jwt_algorithm: str = "HS256"
    access_token_expire_minutes: int = 15
    refresh_token_expire_days: int = 30
    groq_api_key: str | None = Field(default=None, repr=False)
    groq_model: str = "openai/gpt-oss-120b"
    embedding_model: str = "sentence-transformers/all-MiniLM-L6-v2"
    chroma_persist_directory: str = "data/chroma"
    ai_chunk_size: int = 1200
    ai_chunk_overlap: int = 150
    ai_retrieval_top_k: int = 3
    ai_retrieval_min_score: float = 0.25
    ai_upload_max_bytes: int = 5_000_000
    ai_timeout_seconds: float = 30.0
    ai_max_retries: int = 2
    mcp_internal_service_token: str | None = Field(default=None, repr=False)
    app_env: str = "development"
    cors_origins: str = "http://localhost:5173,http://127.0.0.1:5173"

    model_config = SettingsConfigDict(
        env_file=".env",
        env_file_encoding="utf-8",
        extra="ignore",
    )

    @model_validator(mode="after")
    def validate_production_secrets(self) -> "Settings":
        if self.app_env.lower() == "production":
            if (
                not self.jwt_secret_key
                or self.jwt_secret_key == "development-only-change-this-secret"
            ):
                raise ValueError("JWT_SECRET_KEY must be configured in production")
            if not self.mcp_internal_service_token:
                raise ValueError("MCP_INTERNAL_SERVICE_TOKEN must be configured in production")
        elif not self.mcp_internal_service_token:
            self.mcp_internal_service_token = secrets.token_urlsafe(32)
        return self


settings = Settings()
