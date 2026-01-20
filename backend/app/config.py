"""
Application configuration management.
Loads settings from environment variables with validation.
"""

from functools import lru_cache
from typing import Literal

from pydantic import Field
from pydantic_settings import BaseSettings, SettingsConfigDict


class Settings(BaseSettings):
    """Application settings loaded from environment variables."""

    model_config = SettingsConfigDict(
        env_file=".env",
        env_file_encoding="utf-8",
        case_sensitive=False,
        extra="ignore",
    )

    # Application
    app_name: str = "Legal RAG System"
    app_version: str = "1.0.0"
    debug: bool = False
    environment: Literal["development", "staging", "production"] = "development"

    # API
    api_prefix: str = "/api"
    cors_origins: list[str] = Field(default=["http://localhost:5173", "http://localhost:3000"])

    # Authentication
    jwt_secret: str = Field(default="change-me-in-production")
    jwt_algorithm: str = "HS256"
    jwt_expiration_hours: int = 24
    jwt_refresh_expiration_days: int = 7

    # Supabase
    supabase_url: str = Field(default="")
    supabase_key: str = Field(default="")
    supabase_service_key: str = Field(default="")

    # Pinecone
    pinecone_api_key: str = Field(default="")
    pinecone_index: str = Field(default="legal-rag")
    pinecone_environment: str = Field(default="")

    # LLM Providers
    anthropic_api_key: str = Field(default="")
    openai_api_key: str = Field(default="")
    default_llm_provider: Literal["claude", "openai"] = "claude"
    default_claude_model: str = "claude-sonnet-4-20250514"
    default_openai_model: str = "gpt-4-turbo-preview"

    # Embeddings
    embedding_model: str = "all-MiniLM-L6-v2"
    embedding_dimension: int = 384

    # AWS S3
    aws_access_key_id: str = Field(default="")
    aws_secret_access_key: str = Field(default="")
    aws_region: str = Field(default="us-east-1")
    aws_s3_bucket: str = Field(default="")

    # Local Storage
    local_storage_path: str = Field(default="./storage")
    max_upload_size_mb: int = 50

    # RAG Settings
    chunk_size: int = 600
    chunk_overlap: int = 100
    retrieval_top_k: int = 10
    rerank_top_k: int = 5

    # Scheduler
    scheduler_timezone: str = "America/New_York"


@lru_cache
def get_settings() -> Settings:
    """Get cached settings instance."""
    return Settings()


settings = get_settings()
