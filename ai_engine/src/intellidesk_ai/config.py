"""Environment-backed AI-engine configuration."""

from pydantic import Field
from pydantic_settings import BaseSettings, SettingsConfigDict


class AISettings(BaseSettings):
    """Provider-neutral settings; credentials remain optional until a provider is selected."""

    llm_provider: str = "none"
    llm_model: str = "openai/gpt-oss-120b"
    groq_model: str = "openai/gpt-oss-120b"
    embedding_provider: str = "none"
    llm_api_key: str | None = Field(default=None, repr=False)
    groq_api_key: str | None = Field(default=None, repr=False)
    embedding_model: str = "sentence-transformers/all-MiniLM-L6-v2"
    chroma_persist_directory: str = "data/chroma"
    ai_chunk_size: int = Field(default=1200, ge=200, le=10000)
    ai_chunk_overlap: int = Field(default=150, ge=0, le=2000)
    ai_retrieval_top_k: int = Field(default=3, ge=1, le=20)
    ai_retrieval_min_score: float = Field(default=0.25, ge=0, le=1)
    ai_upload_max_bytes: int = Field(default=5_000_000, ge=1_024, le=50_000_000)
    embedding_api_key: str | None = Field(default=None, repr=False)
    ai_timeout_seconds: float = Field(default=30.0, gt=0, le=300)
    ai_max_retries: int = Field(default=2, ge=0, le=5)
    ai_retry_backoff_seconds: float = Field(default=0.1, ge=0, le=60)
    ai_log_sensitive_data: bool = False

    model_config = SettingsConfigDict(env_file=".env", env_file_encoding="utf-8", extra="ignore")
