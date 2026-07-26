"""
Centralized application configuration.

All runtime configuration is pulled from environment variables (or a .env
file in local development) via pydantic-settings. Nothing sensitive is
hard-coded, and every value has a documented default so the app can boot
in a fresh Docker Compose environment with zero manual setup.
"""
from functools import lru_cache
from typing import Literal

from pydantic_settings import BaseSettings, SettingsConfigDict


class Settings(BaseSettings):
    model_config = SettingsConfigDict(env_file=".env", extra="ignore")

    # --- App ---
    APP_NAME: str = "AI Website Chatbot Platform"
    ENV: Literal["development", "test", "production"] = "development"
    DEBUG: bool = True
    API_V1_PREFIX: str = "/api/v1"

    # --- Security ---
    JWT_SECRET_KEY: str = "change-me-in-production-this-is-not-secure"
    JWT_ALGORITHM: str = "HS256"
    ACCESS_TOKEN_EXPIRE_MINUTES: int = 60 * 24  # 24h
    REFRESH_TOKEN_EXPIRE_MINUTES: int = 60 * 24 * 7  # 7 days

    # --- Database ---
    DATABASE_URL: str = (
        "postgresql+asyncpg://chatbot:chatbot@postgres:5432/chatbot"
    )
    SYNC_DATABASE_URL: str = (
        "postgresql+psycopg2://chatbot:chatbot@postgres:5432/chatbot"
    )

    # --- Redis (rate limiting, response caching) ---
    REDIS_URL: str = "redis://redis:6379/0"

    # --- Embeddings ---
    # "local" uses sentence-transformers (no API key required, runs in-container).
    # "openai" uses OpenAI's embeddings API (higher quality, needs OPENAI_API_KEY).
    EMBEDDING_PROVIDER: Literal["local", "openai"] = "local"
    LOCAL_EMBEDDING_MODEL: str = "BAAI/bge-small-en-v1.5"
    OPENAI_EMBEDDING_MODEL: str = "text-embedding-3-small"
    EMBEDDING_DIM: int = 384  # bge-small = 384; text-embedding-3-small = 1536

    # --- LLM provider ---
    LLM_PROVIDER: Literal["openai", "ollama"] = "openai"
    OPENAI_API_KEY: str = ""
    OPENAI_CHAT_MODEL: str = "gpt-4o-mini"
    OLLAMA_BASE_URL: str = "http://ollama:11434"
    OLLAMA_MODEL: str = "llama3.1"

    # --- RAG tuning ---
    CHUNK_SIZE_TOKENS: int = 400
    CHUNK_OVERLAP_TOKENS: int = 60
    RETRIEVAL_TOP_K: int = 8
    RERANK_TOP_N: int = 4
    DENSE_WEIGHT: float = 0.6
    BM25_WEIGHT: float = 0.4

    # --- Uploads ---
    MAX_UPLOAD_MB: int = 25
    UPLOAD_DIR: str = "/app/uploads"

    # --- Rate limiting ---
    RATE_LIMIT_PER_MINUTE: int = 60

    # --- CORS ---
    CORS_ORIGINS: list[str] = ["http://localhost:3000", "http://localhost:8080"]


@lru_cache
def get_settings() -> Settings:
    return Settings()


settings = get_settings()
