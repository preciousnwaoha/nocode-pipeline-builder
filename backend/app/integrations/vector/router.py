"""
Vector store factory.

get_vector_store() returns the configured vector store singleton.
Reads VECTOR_STORE_TYPE from settings:
  "chroma"   → ChromaVectorStore (default, local persistent)
  "pgvector" → (future) PgVectorStore

The instance is created once and reused across requests.
"""
from __future__ import annotations

from app.integrations.vector.base import BaseVectorStore

_store: BaseVectorStore | None = None


def get_vector_store() -> BaseVectorStore:
    global _store
    if _store is not None:
        return _store

    from app.core.config import settings

    if settings.vector_store_type == "chroma":
        from app.integrations.vector.chroma import ChromaVectorStore
        _store = ChromaVectorStore(persist_dir=settings.chroma_persist_dir)
    else:
        raise RuntimeError(
            f"Unknown VECTOR_STORE_TYPE '{settings.vector_store_type}'. "
            "Supported: 'chroma'"
        )

    return _store
