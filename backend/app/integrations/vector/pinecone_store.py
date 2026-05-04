"""
Pinecone vector store backend.

Uses one Pinecone index for all Knowledge Bases, with namespaces to isolate
each KB: namespace = kb-{kb_id}.

Chunk text is stored in Pinecone metadata alongside the embedding so that
list_chunks() can reconstruct ChunkRecord without a separate store.

Requires:
  pip install pinecone
  VECTOR_STORE_TYPE=pinecone
  PINECONE_API_KEY=...
  PINECONE_INDEX_NAME=...  (must already exist in your Pinecone project)

The index must be created with dimension=1536 and metric=cosine.
"""
from __future__ import annotations

from typing import List, Optional

from app.integrations.vector.base import BaseVectorStore, ChunkRecord, SearchResult

# Metadata key used to store chunk text inside Pinecone
_TEXT_KEY = "__text__"
_DOC_ID_KEY = "__doc_id__"
_CHUNK_INDEX_KEY = "__chunk_index__"


class PineconeVectorStore(BaseVectorStore):
    def __init__(self, api_key: str, index_name: str) -> None:
        self._api_key = api_key
        self._index_name = index_name
        self._index = None

    def _get_index(self):
        if self._index is None:
            try:
                from pinecone import Pinecone
            except ImportError as exc:
                raise RuntimeError(
                    "pinecone is not installed. Run: pip install pinecone"
                ) from exc
            pc = Pinecone(api_key=self._api_key)
            self._index = pc.Index(self._index_name)
        return self._index

    def _namespace(self, kb_id: str) -> str:
        return f"kb-{kb_id}"

    # ------------------------------------------------------------------ #

    async def upsert(
        self,
        kb_id: str,
        chunks: List[ChunkRecord],
        embeddings: List[List[float]],
    ) -> None:
        import asyncio
        index = self._get_index()
        namespace = self._namespace(kb_id)

        vectors = []
        for chunk, embedding in zip(chunks, embeddings):
            metadata = {
                _TEXT_KEY: chunk.text,
                _DOC_ID_KEY: chunk.doc_id,
                _CHUNK_INDEX_KEY: chunk.chunk_index,
                **{k: v for k, v in (chunk.metadata or {}).items()
                   if isinstance(v, (str, int, float, bool))},  # Pinecone metadata must be scalar
            }
            vectors.append({"id": chunk.id, "values": embedding, "metadata": metadata})

        # Pinecone upsert is synchronous — run in thread
        await asyncio.to_thread(
            index.upsert, vectors=vectors, namespace=namespace
        )

    async def search(
        self,
        kb_id: str,
        query_embedding: List[float],
        top_k: int = 5,
        score_threshold: Optional[float] = None,
    ) -> List[SearchResult]:
        import asyncio
        index = self._get_index()
        namespace = self._namespace(kb_id)

        def _query():
            return index.query(
                vector=query_embedding,
                top_k=top_k,
                namespace=namespace,
                include_metadata=True,
            )

        response = await asyncio.to_thread(_query)

        results: List[SearchResult] = []
        for match in response.matches:
            score = float(match.score)
            if score_threshold is not None and score < score_threshold:
                continue
            meta = match.metadata or {}
            text = meta.pop(_TEXT_KEY, "")
            meta.pop(_DOC_ID_KEY, None)
            meta.pop(_CHUNK_INDEX_KEY, None)
            results.append(SearchResult(
                chunk_id=match.id,
                text=text,
                score=score,
                metadata=meta,
            ))
        return results

    async def delete_kb(self, kb_id: str) -> None:
        import asyncio
        index = self._get_index()
        namespace = self._namespace(kb_id)
        await asyncio.to_thread(
            index.delete, delete_all=True, namespace=namespace
        )

    async def list_chunks(
        self,
        kb_id: str,
        limit: int = 50,
        offset: int = 0,
    ) -> List[ChunkRecord]:
        """
        Pinecone doesn't support offset-based pagination natively.
        We list vector IDs via the list endpoint (requires serverless index),
        then fetch their metadata in a single fetch call.
        """
        import asyncio
        index = self._get_index()
        namespace = self._namespace(kb_id)

        def _list_and_fetch():
            # Collect IDs up to offset+limit, then slice
            ids = []
            for page in index.list(namespace=namespace, limit=min(limit + offset, 1000)):
                ids.extend(page)
                if len(ids) >= limit + offset:
                    break
            ids = ids[offset: offset + limit]
            if not ids:
                return []
            fetch_response = index.fetch(ids=ids, namespace=namespace)
            chunks = []
            for vid, vec in fetch_response.vectors.items():
                meta = vec.metadata or {}
                text = meta.get(_TEXT_KEY, "")
                doc_id = meta.get(_DOC_ID_KEY, "")
                chunk_index = int(meta.get(_CHUNK_INDEX_KEY, 0))
                user_meta = {k: v for k, v in meta.items()
                             if k not in (_TEXT_KEY, _DOC_ID_KEY, _CHUNK_INDEX_KEY)}
                chunks.append(ChunkRecord(
                    id=vid,
                    kb_id=kb_id,
                    doc_id=doc_id,
                    chunk_index=chunk_index,
                    text=text,
                    metadata=user_meta,
                ))
            # Sort by doc_id + chunk_index for consistent ordering
            chunks.sort(key=lambda c: (c.doc_id, c.chunk_index))
            return chunks

        return await asyncio.to_thread(_list_and_fetch)

    async def delete_chunks_by_doc(self, kb_id: str, doc_id: str) -> int:
        """
        Pinecone serverless supports filter-based delete.
        Pod-based indexes require fetching IDs first.
        """
        import asyncio
        index = self._get_index()
        namespace = self._namespace(kb_id)

        def _delete():
            try:
                # Serverless: filter delete
                index.delete(
                    filter={_DOC_ID_KEY: {"$eq": doc_id}},
                    namespace=namespace,
                )
                return -1  # count unknown for filter delete
            except Exception:
                # Pod-based fallback: list all, filter by doc_id metadata, delete by IDs
                to_delete = []
                for page in index.list(namespace=namespace, limit=1000):
                    fetch_resp = index.fetch(ids=page, namespace=namespace)
                    for vid, vec in fetch_resp.vectors.items():
                        if (vec.metadata or {}).get(_DOC_ID_KEY) == doc_id:
                            to_delete.append(vid)
                if to_delete:
                    index.delete(ids=to_delete, namespace=namespace)
                return len(to_delete)

        return await asyncio.to_thread(_delete)

    async def clear_kb(self, kb_id: str) -> int:
        await self.delete_kb(kb_id)
        return -1  # count unknown
