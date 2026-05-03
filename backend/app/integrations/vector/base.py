"""
Shared contracts for vector store integrations.

ChunkRecord  — one chunk of text with its metadata, ready to be upserted
SearchResult — one result returned by a similarity search

BaseVectorStore — abstract interface all vector store backends implement.

All methods are async. Blocking backends (e.g. ChromaDB) must wrap calls in
asyncio.to_thread() inside their implementations.
"""
from __future__ import annotations

from abc import ABC, abstractmethod
from dataclasses import dataclass, field
from typing import Any, Dict, List, Optional


@dataclass
class ChunkRecord:
    """One text chunk with its identity and provenance."""
    id: str                              # globally unique chunk id (uuid)
    kb_id: str                           # knowledge base this chunk belongs to
    doc_id: str                          # source document identifier
    chunk_index: int                     # position within the document
    text: str                            # the chunk text
    metadata: Dict[str, Any] = field(default_factory=dict)
    # Optional: metadata keys useful for filtering — e.g. {"filename": "doc.pdf"}


@dataclass
class SearchResult:
    """One result from a similarity search."""
    chunk_id: str
    text: str
    score: float                         # cosine similarity or distance (higher = more relevant)
    metadata: Dict[str, Any] = field(default_factory=dict)


class BaseVectorStore(ABC):
    @abstractmethod
    async def upsert(
        self,
        kb_id: str,
        chunks: List[ChunkRecord],
        embeddings: List[List[float]],
    ) -> None:
        """
        Insert or update chunks in the collection for kb_id.
        chunks[i] pairs with embeddings[i].
        """
        ...

    @abstractmethod
    async def search(
        self,
        kb_id: str,
        query_embedding: List[float],
        top_k: int = 5,
        score_threshold: Optional[float] = None,
    ) -> List[SearchResult]:
        """
        Return up to top_k chunks most similar to query_embedding.
        If score_threshold is set, results below it are excluded.
        """
        ...

    @abstractmethod
    async def delete_kb(self, kb_id: str) -> None:
        """Drop the entire collection for kb_id. No-op if it doesn't exist."""
        ...

    @abstractmethod
    async def list_chunks(
        self,
        kb_id: str,
        limit: int = 50,
        offset: int = 0,
    ) -> List[ChunkRecord]:
        """Return chunks for the KB, ordered by doc_id + chunk_index."""
        ...

    @abstractmethod
    async def delete_chunks_by_doc(self, kb_id: str, doc_id: str) -> int:
        """Delete all chunks for a specific document. Returns count deleted."""
        ...

    @abstractmethod
    async def clear_kb(self, kb_id: str) -> int:
        """Delete all chunks in a KB. Returns count deleted."""
        ...
