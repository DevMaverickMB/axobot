"""
Application Configuration
Loads settings from environment variables with validation.
"""

from typing import List
from functools import lru_cache

from pydantic import field_validator, AnyHttpUrl
from pydantic_settings import BaseSettings, SettingsConfigDict


class Settings(BaseSettings):
    """Application settings loaded from environment variables."""

    model_config = SettingsConfigDict(
        env_file=".env",
        env_file_encoding="utf-8",
        case_sensitive=True,
        extra="ignore",
    )

    # Application
    APP_NAME: str = "AxoBot"
    VERSION: str = "0.1.0"
    DEBUG: bool = False
    ENVIRONMENT: str = "development"  # development, staging, production

    # API
    API_HOST: str = "0.0.0.0"
    API_PORT: int = 8000
    API_PREFIX: str = "/v1"

    # Security
    SECRET_KEY: str = "your-super-secret-key-change-in-production"
    JWT_ALGORITHM: str = "HS256"
    JWT_EXPIRATION_HOURS: int = 24
    API_KEY_HEADER: str = "X-API-Key"

    # CORS
    CORS_ORIGINS: List[str] = ["http://localhost:3000", "http://localhost:5173"]

    @field_validator("CORS_ORIGINS", mode="before")
    @classmethod
    def parse_cors_origins(cls, v):
        if isinstance(v, str):
            # Try to parse as JSON first
            import json
            try:
                parsed = json.loads(v)
                if isinstance(parsed, list):
                    return parsed
            except json.JSONDecodeError:
                pass
            # Fall back to comma-separated
            return [origin.strip() for origin in v.split(",")]
        return v

    # Database
    DATABASE_URL: str = "postgresql+asyncpg://postgres:postgres@localhost:5432/axobot"
    DATABASE_POOL_SIZE: int = 20
    DATABASE_MAX_OVERFLOW: int = 10

    # Redis
    REDIS_URL: str = "redis://localhost:6379/0"
    REDIS_CACHE_TTL: int = 3600  # 1 hour

    # Celery
    CELERY_BROKER_URL: str = "redis://localhost:6379/1"
    CELERY_RESULT_BACKEND: str = "redis://localhost:6379/2"

    # LLM Provider Selection
    LLM_PROVIDER: str = "gemini"  # Options: "gemini", "openrouter", or "nvidia"

    # Google Gemini (Free Tier LLM)
    GOOGLE_API_KEY: str = ""
    GEMINI_MODEL_FAST: str = "gemini-2.0-flash"  # For quick tasks (query rewriting, intent)
    GEMINI_MODEL_PRO: str = "gemini-2.0-flash"   # For complex RAG responses

    # OpenRouter (Alternative LLM Provider)
    OPENROUTER_API_KEY: str = ""
    OPENROUTER_MODEL_FAST: str = "google/gemini-2.0-flash-exp:free"  # Fast, free model
    OPENROUTER_MODEL_PRO: str = "google/gemini-2.0-flash-exp:free"   # Pro model
    OPENROUTER_SITE_URL: str = "http://localhost:8000"  # Your site URL for OpenRouter
    OPENROUTER_APP_NAME: str = "AxoBot"  # Your app name for OpenRouter

    # NVIDIA (5-10K Free Credits - renewal unclear)
    NVIDIA_API_KEY: str = ""
    NVIDIA_MODEL_FAST: str = "nvidia/nemotron-3-nano-30b-a3b"  # Fast, efficient model
    NVIDIA_MODEL_PRO: str = "nvidia/nemotron-3-nano-30b-a3b"   # Pro model (can use different model)

    # Embeddings (Local sentence-transformers - Free)
    EMBEDDING_MODEL: str = "all-MiniLM-L6-v2"
    EMBEDDING_DIMENSION: int = 384

    # ChromaDB (Local Vector Database - Free)
    CHROMA_PERSIST_DIR: str = "./chroma_data"
    CHROMA_COLLECTION_PREFIX: str = "tenant_"

    # Widget
    WIDGET_CDN_URL: str = "http://localhost:5173"

    # Crawling
    MAX_CRAWL_PAGES: int = 500
    CRAWL_TIMEOUT_SECONDS: int = 30
    CRAWL_RATE_LIMIT: float = 1.0  # requests per second

    # Rate Limiting
    RATE_LIMIT_REQUESTS: int = 100
    RATE_LIMIT_WINDOW_SECONDS: int = 60

    # LLM Settings
    LLM_MAX_TOKENS: int = 4096
    LLM_TEMPERATURE: float = 0.7
    LLM_TIMEOUT_SECONDS: int = 60

    # RAG Settings
    RAG_TOP_K: int = 5
    RAG_MIN_RELEVANCE_SCORE: float = 0.7
    CHUNK_SIZE: int = 1000
    CHUNK_OVERLAP: int = 200


@lru_cache
def get_settings() -> Settings:
    """Get cached settings instance."""
    return Settings()


settings = get_settings()
