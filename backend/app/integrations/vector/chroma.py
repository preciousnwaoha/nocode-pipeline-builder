"""
ChromaDB vector store backend.

ChromaDB is synchronous — all calls are wrapped in asyncio.to_thread() so
FastAPI's async event loop is never blocked.

Collections are named  kb_{kb_id}  (one per Knowledge Base).

Chunk metadata stored per document:
  _doc_id, _chunk_index, _text  (prefixed with _ to avoid collision with user metadata)
"""
from __future__ import annotations

import asyncio
import uuid
from typing import Any, Dict, List, Optional

from app.integrations.vector.base import (
    BaseVectorStore,
    ChunkRecord,
    SearchResult,
)


def _collection_name(kb_id: str) -> str:
    # ChromaDB collection names must be 3–63 chars, alphanumeric + dashes
    return f"kb-{kb_id}"


class ChromaVectorStore(BaseVectorStore):
    """
    ChromaDB-backed vector store.
    persist_dir is the directory where ChromaDB stores its data on disk.
    """

    def __init__(self, persist_dir: str = "./chroma_db") -> None:
        self._persist_dir = persist_dir
        self._client: Any = None

    def _get_client(self) -> Any:
        if self._client is None:
            try:
                import chromadb
            except ImportError as exc:
                raise RuntimeError(
                    "ChromaDB is not installed. Run: pip install chromadb"
                ) from exc
            self._client = chromadb.PersistentClient(path=self._persist_dir)
        return self._client

    def _get_or_create_collection(self, kb_id: str) -> Any:
        client = self._get_client()
        return client.get_or_create_collection(
            name=_collection_name(kb_id),
            metadata={"hnsw:space": "cosine"},
        )

    # ------------------------------------------------------------------

    async def upsert(
        self,
        kb_id: str,
        chunks: List[ChunkRecord],
        embeddings: List[List[float]],
    ) -> None:
        def _sync():
            col = self._get_or_create_collection(kb_id)
            col.upsert(
                ids=[c.id for c in chunks],
                embeddings=embeddings,
                documents=[c.text for c in chunks],
                metadatas=[
                    {
                        "_doc_id": c.doc_id,
                        "_chunk_index": c.chunk_index,
                        **c.metadata,
                    }
                    for c in chunks
                ],
            )
        await asyncio.to_thread(_sync)

    async def search(
        self,
        kb_id: str,
        query_embedding: List[float],
        top_k: int = 5,
        score_threshold: Optional[float] = None,
    ) -> List[SearchResult]:
        def _sync():
            col = self._get_or_create_collection(kb_id)
            # ChromaDB returns distances (lower = more similar for cosine).
            # We convert to similarity score: 1 - distance.
            result = col.query(
                query_embeddings=[query_embedding],
                n_results=min(top_k, max(1, col.count())),
                include=["documents", "metadatas", "distances"],
            )
            items: List[SearchResult] = []
            for doc, meta, dist in zip(
                result["documents"][0],
                result["metadatas"][0],
                result["distances"][0],
            ):
                score = 1.0 - dist
                if score_threshold is not None and score < score_threshold:
                    continue
                chunk_id = result["ids"][0][len(items)]  # parallel index
                user_meta = {k: v for k, v in meta.items() if not k.startswith("_")}
                items.append(SearchResult(chunk_id=chunk_id, text=doc, score=score, metadata=user_meta))
            return items

        return await asyncio.to_thread(_sync)

    async def delete_kb(self, kb_id: str) -> None:
        def _sync():
            client = self._get_client()
            try:
                client.delete_collection(_collection_name(kb_id))
            except Exception:
                pass  # collection didn't exist — that's fine
        await asyncio.to_thread(_sync)

    async def list_chunks(
        self,
        kb_id: str,
        limit: int = 50,
        offset: int = 0,
    ) -> List[ChunkRecord]:
        def _sync():
            col = self._get_or_create_collection(kb_id)
            total = col.count()
            if total == 0 or offset >= total:
                return []
            # ChromaDB get() doesn't support pagination natively — we fetch
            # all IDs then slice. Fine for reasonable KB sizes.
            all_ids_result = col.get(include=[])  # metadata-only, fast
            all_ids = all_ids_result["ids"]
            sliced = all_ids[offset: offset + limit]
            if not sliced:
                return []
            result = col.get(ids=sliced, include=["documents", "metadatas"])
            chunks = []
            for cid, doc, meta in zip(result["ids"], result["documents"], result["metadatas"]):
                user_meta = {k: v for k, v in meta.items() if not k.startswith("_")}
                chunks.append(ChunkRecord(
                    id=cid,
                    kb_id=kb_id,
                    doc_id=meta.get("_doc_id", ""),
                    chunk_index=int(meta.get("_chunk_index", 0)),
                    text=doc,
                    metadata=user_meta,
                ))
            return chunks
        return await asyncio.to_thread(_sync)

    async def delete_chunks_by_doc(self, kb_id: str, doc_id: str) -> int:
        def _sync():
            col = self._get_or_create_collection(kb_id)
            result = col.get(where={"_doc_id": doc_id}, include=[])
            ids = result["ids"]
            if ids:
                col.delete(ids=ids)
            return len(ids)
        return await asyncio.to_thread(_sync)

    async def clear_kb(self, kb_id: str) -> int:
        def _sync():
            col = self._get_or_create_collection(kb_id)
            count = col.count()
            if count > 0:
                all_ids = col.get(include=[])["ids"]
                col.delete(ids=all_ids)
            return count
        return await asyncio.to_thread(_sync)
