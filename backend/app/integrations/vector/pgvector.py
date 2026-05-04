"""
pgvector vector store backend.

Chunks are stored in the `vector_chunks` table in the same PostgreSQL database
used for all other app data. Requires:
  - PostgreSQL with the pgvector extension installed
  - DATABASE_URL pointing at that instance
  - `alembic upgrade head` run to create the table + HNSW index

Supports 1536-dim embeddings (text-embedding-3-small, text-embedding-ada-002).
For 3-large (3072-dim) a schema migration is needed — deferred to a future sprint.
"""
from __future__ import annotations

from typing import List, Optional

from sqlalchemy import delete, select

from app.db.engine import AsyncSessionLocal
from app.db.models import VectorChunkModel
from app.integrations.vector.base import BaseVectorStore, ChunkRecord, SearchResult


class PgVectorStore(BaseVectorStore):
    """
    pgvector-backed vector store using the app's existing PostgreSQL session factory.
    Cosine similarity via pgvector's <=> operator; HNSW index created by Alembic.
    """

    async def upsert(
        self,
        kb_id: str,
        chunks: List[ChunkRecord],
        embeddings: List[List[float]],
    ) -> None:
        from pgvector.sqlalchemy import Vector
        async with AsyncSessionLocal() as session:
            for chunk, embedding in zip(chunks, embeddings):
                # Use merge (upsert by primary key)
                existing = await session.get(VectorChunkModel, chunk.id)
                if existing:
                    existing.text = chunk.text
                    existing.metadata_ = chunk.metadata or None
                    existing.embedding = embedding
                else:
                    session.add(VectorChunkModel(
                        id=chunk.id,
                        kb_id=chunk.kb_id,
                        doc_id=chunk.doc_id,
                        chunk_index=chunk.chunk_index,
                        text=chunk.text,
                        metadata_=chunk.metadata or None,
                        embedding=embedding,
                    ))
            await session.commit()

    async def search(
        self,
        kb_id: str,
        query_embedding: List[float],
        top_k: int = 5,
        score_threshold: Optional[float] = None,
    ) -> List[SearchResult]:
        async with AsyncSessionLocal() as session:
            # Include the distance as a labelled column so we can read it from the result row.
            # pgvector cosine_distance = 1 - cosine_similarity, so similarity = 1 - distance.
            distance_col = VectorChunkModel.embedding.cosine_distance(query_embedding).label("distance")
            stmt = (
                select(VectorChunkModel, distance_col)
                .where(VectorChunkModel.kb_id == kb_id)
                .order_by(distance_col)
                .limit(top_k)
            )
            rows = (await session.execute(stmt)).all()  # each row is (VectorChunkModel, float)

            results: List[SearchResult] = []
            for chunk_row, distance in rows:
                score = 1.0 - float(distance)
                if score_threshold is not None and score < score_threshold:
                    continue
                results.append(SearchResult(
                    chunk_id=chunk_row.id,
                    text=chunk_row.text,
                    score=score,
                    metadata=chunk_row.metadata_ or {},
                ))
            return results

    async def delete_kb(self, kb_id: str) -> None:
        async with AsyncSessionLocal() as session:
            await session.execute(
                delete(VectorChunkModel).where(VectorChunkModel.kb_id == kb_id)
            )
            await session.commit()

    async def list_chunks(
        self,
        kb_id: str,
        limit: int = 50,
        offset: int = 0,
    ) -> List[ChunkRecord]:
        async with AsyncSessionLocal() as session:
            stmt = (
                select(VectorChunkModel)
                .where(VectorChunkModel.kb_id == kb_id)
                .order_by(VectorChunkModel.doc_id, VectorChunkModel.chunk_index)
                .limit(limit)
                .offset(offset)
            )
            rows = (await session.execute(stmt)).scalars().all()
            return [
                ChunkRecord(
                    id=row.id,
                    kb_id=row.kb_id,
                    doc_id=row.doc_id,
                    chunk_index=row.chunk_index,
                    text=row.text,
                    metadata=row.metadata_ or {},
                )
                for row in rows
            ]

    async def delete_chunks_by_doc(self, kb_id: str, doc_id: str) -> int:
        async with AsyncSessionLocal() as session:
            result = await session.execute(
                delete(VectorChunkModel)
                .where(VectorChunkModel.kb_id == kb_id, VectorChunkModel.doc_id == doc_id)
                .returning(VectorChunkModel.id)
            )
            await session.commit()
            return len(result.fetchall())

    async def clear_kb(self, kb_id: str) -> int:
        async with AsyncSessionLocal() as session:
            result = await session.execute(
                delete(VectorChunkModel)
                .where(VectorChunkModel.kb_id == kb_id)
                .returning(VectorChunkModel.id)
            )
            await session.commit()
            return len(result.fetchall())
