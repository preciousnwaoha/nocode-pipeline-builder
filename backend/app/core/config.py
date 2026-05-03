from __future__ import annotations

from typing import Optional

from pydantic_settings import BaseSettings, SettingsConfigDict


class Settings(BaseSettings):
    model_config = SettingsConfigDict(env_file=".env", extra="ignore")

    openai_api_key: Optional[str] = None
    anthropic_api_key: Optional[str] = None
    gemini_api_key: Optional[str] = None
    openrouter_api_key: Optional[str] = None
    # Search providers (exa is default)
    exa_api_key: Optional[str] = None
    tavily_api_key: Optional[str] = None
    brave_api_key: Optional[str] = None
    # Google disabled — requires Custom Search Engine ID; kept for future use
    google_api_key: Optional[str] = None
    google_search_engine_id: Optional[str] = None
    # Local/dev file storage. Production should replace this with object storage.
    file_storage_dir: str = "/tmp/nocode-pipeline-builder-files"
    max_upload_bytes: int = 10 * 1024 * 1024
    max_text_extract_bytes: int = 1 * 1024 * 1024
    # Enable in production to resolve outbound HTTP hosts and reject private IPs.
    enforce_dns_egress_checks: bool = False
    # Vector store — "chroma" (local default) | "pgvector" (production)
    vector_store_type: str = "chroma"
    chroma_persist_dir: str = "./chroma_db"
    # Embedding providers — falls back to openai_api_key when not set
    openai_embedding_key: Optional[str] = None


settings = Settings()
