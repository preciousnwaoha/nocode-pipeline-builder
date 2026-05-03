"""
Vector Upsert node executor.

Embeds a list of text chunks and upserts them into the specified Knowledge Base.
Embedding happens here using the KB's configured embedding model — users do not
wire an Embedder node manually.

Re-ingesting the same doc_id replaces its previous chunks (idempotent).
"""
from __future__ import annotations

import json
import uuid
from typing import Any, Dict, List

import app.db.engine as _db_engine
from app.db.repositories.knowledge_bases import KnowledgeBaseRepository
from app.domain.execution.context import NodeExecutionContext
from app.domain.nodes.base import BaseNodeExecutor
from app.integrations.embeddings.base import EmbeddingRequest
from app.integrations.embeddings.router import get_embedding_provider
from app.integrations.vector.base import ChunkRecord
from app.integrations.vector.router import get_vector_store


class VectorUpsertExecutor(BaseNodeExecutor):
    """
    Embeds and upserts text chunks into a Knowledge Base.

    Inputs:
      chunks            — list[str] of text chunks (from textSplitter or any list output)
      knowledge_base_id — ID of the target Knowledge Base (required)
      doc_id            — source document identifier (optional, auto-generated if absent)
                          Re-using the same doc_id replaces the previous chunks for that doc.
      metadata          — JSON string of key-value pairs attached to every chunk (optional)

    Outputs:
      upserted_count — number of chunks stored
      doc_id         — the doc_id used (echoed back for downstream reference)
    """

    async def execute(self, ctx: NodeExecutionContext) -> Dict[str, Any]:
        # --- resolve inputs ---
        raw_chunks = ctx.resolved_inputs.get("chunks")
        if isinstance(raw_chunks, str):
            # Unwrap if the upstream node serialised the list as a string
            try:
                raw_chunks = json.loads(raw_chunks)
            except (json.JSONDecodeError, TypeError):
                raw_chunks = [raw_chunks]

        if not isinstance(raw_chunks, list) or not raw_chunks:
            raise ValueError(
                f"VectorUpsert node '{ctx.node_id}': 'chunks' must be a non-empty list of strings."
            )

        chunks: List[str] = [str(c) for c in raw_chunks if str(c).strip()]
        if not chunks:
            raise ValueError(
                f"VectorUpsert node '{ctx.node_id}': all chunks are empty after stripping."
            )

        kb_id = str(ctx.resolved_inputs.get("knowledge_base_id") or "").strip()
        if not kb_id:
            raise ValueError(
                f"VectorUpsert node '{ctx.node_id}': 'knowledge_base_id' is required."
            )

        doc_id = str(ctx.resolved_inputs.get("doc_id") or "").strip() or str(uuid.uuid4())

        raw_meta = ctx.resolved_inputs.get("metadata") or ""
        metadata: Dict[str, Any] = {}
        if raw_meta:
            try:
                metadata = json.loads(str(raw_meta))
            except (json.JSONDecodeError, TypeError):
                metadata = {"raw": str(raw_meta)}

        # --- load KB to get embedding model ---
        async with _db_engine.AsyncSessionLocal() as session:
            kb_repo = KnowledgeBaseRepository(session)
            kb = await kb_repo.get(kb_id)
            if kb is None:
                raise ValueError(
                    f"VectorUpsert node '{ctx.node_id}': "
                    f"Knowledge Base '{kb_id}' not found."
                )
            embedding_model = kb.embedding_model

        # --- delete previous chunks for this doc_id (idempotent re-ingest) ---
        vs = get_vector_store()
        await vs.delete_chunks_by_doc(kb_id, doc_id)

        # --- embed ---
        provider = get_embedding_provider(embedding_model)
        emb_response = await provider.embed(
            EmbeddingRequest(texts=chunks, model=embedding_model)
        )

        # --- build chunk records ---
        chunk_records = [
            ChunkRecord(
                id=str(uuid.uuid4()),
                kb_id=kb_id,
                doc_id=doc_id,
                chunk_index=i,
                text=text,
                metadata=metadata,
            )
            for i, text in enumerate(chunks)
        ]

        # --- upsert into vector store ---
        await vs.upsert(kb_id, chunk_records, emb_response.embeddings)

        # --- update KB counters ---
        # Count distinct docs: delta_docs=1 if this is a re-ingest (same doc_id),
        # we always +1 here but it's best-effort denormalisation.
        async with _db_engine.AsyncSessionLocal() as session:
            kb_repo = KnowledgeBaseRepository(session)
            await kb_repo.update_counts(
                kb_id,
                delta_docs=1,
                delta_chunks=len(chunks),
            )

        return {
            "upserted_count": len(chunks),
            "doc_id":         doc_id,
        }
