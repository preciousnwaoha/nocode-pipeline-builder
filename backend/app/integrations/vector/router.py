"""
Vector store factory.

get_vector_store() returns the configured vector store singleton.
Controlled by VECTOR_STORE_TYPE in settings (.env):

  "chroma"   → ChromaVectorStore  (default — local dev, zero infrastructure)
  "pgvector" → PgVectorStore      (self-hosted prod — requires PostgreSQL + pgvector)
  "pinecone" → PineconeVectorStore (managed cloud — requires PINECONE_API_KEY + PINECONE_INDEX_NAME)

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

    vst = settings.vector_store_type

    if vst == "chroma":
        from app.integrations.vector.chroma import ChromaVectorStore
        _store = ChromaVectorStore(persist_dir=settings.chroma_persist_dir)

    elif vst == "pgvector":
        from app.integrations.vector.pgvector import PgVectorStore
        _store = PgVectorStore()

    elif vst == "pinecone":
        if not settings.pinecone_api_key:
            raise RuntimeError("PINECONE_API_KEY is required when VECTOR_STORE_TYPE=pinecone")
        if not settings.pinecone_index_name:
            raise RuntimeError("PINECONE_INDEX_NAME is required when VECTOR_STORE_TYPE=pinecone")
        from app.integrations.vector.pinecone_store import PineconeVectorStore
        _store = PineconeVectorStore(
            api_key=settings.pinecone_api_key,
            index_name=settings.pinecone_index_name,
        )

    else:
        raise RuntimeError(
            f"Unknown VECTOR_STORE_TYPE '{vst}'. "
            "Supported: 'chroma', 'pgvector', 'pinecone'"
        )

    return _store
