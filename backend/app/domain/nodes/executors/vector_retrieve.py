"""
Vector Retrieve node executor.

Embeds a query string and performs similarity search against the specified
Knowledge Base, returning the most relevant chunks.

The `context` output pre-joins retrieved chunks with separators — it plugs
directly into an LLM prompt variable without further processing:
  "Answer based on this context:\n{{ vectorRetrieve_0.context }}"
"""
from __future__ import annotations

from typing import Any, Dict

import app.db.engine as _db_engine
from app.db.repositories.knowledge_bases import KnowledgeBaseRepository
from app.domain.execution.context import NodeExecutionContext
from app.domain.nodes.base import BaseNodeExecutor
from app.integrations.embeddings.base import EmbeddingRequest
from app.integrations.embeddings.router import get_embedding_provider
from app.integrations.vector.router import get_vector_store

_CONTEXT_SEPARATOR = "\n\n---\n\n"


class VectorRetrieveExecutor(BaseNodeExecutor):
    """
    Semantic similarity search over a Knowledge Base.

    Inputs:
      query             — search query (required)
      knowledge_base_id — ID of the Knowledge Base to search (required)
      top_k             — number of results to return (default 5, max 20)
      score_threshold   — minimum similarity score 0–1 (optional, default no filter)

    Outputs:
      results          — list[str] of chunk texts (most relevant first)
      result_scores    — list[float] of similarity scores (parallel to results)
      result_metadata  — list[dict] of chunk metadata (parallel to results)
      context          — str — chunks joined with separators, ready for LLM prompt
    """

    async def execute(self, ctx: NodeExecutionContext) -> Dict[str, Any]:
        query = str(ctx.resolved_inputs.get("query") or "").strip()
        if not query:
            raise ValueError(
                f"VectorRetrieve node '{ctx.node_id}': 'query' is required."
            )

        kb_id = str(ctx.resolved_inputs.get("knowledge_base_id") or "").strip()
        if not kb_id:
            raise ValueError(
                f"VectorRetrieve node '{ctx.node_id}': 'knowledge_base_id' is required."
            )

        try:
            top_k = int(ctx.resolved_inputs.get("top_k") or 5)
            top_k = max(1, min(top_k, 20))
        except (TypeError, ValueError):
            top_k = 5

        score_threshold = None
        raw_threshold = ctx.resolved_inputs.get("score_threshold")
        if raw_threshold not in (None, "", "0", 0):
            try:
                score_threshold = float(raw_threshold)
            except (TypeError, ValueError):
                score_threshold = None

        # --- load KB to get embedding model ---
        async with _db_engine.AsyncSessionLocal() as session:
            kb_repo = KnowledgeBaseRepository(session)
            kb = await kb_repo.get(kb_id)
            if kb is None:
                raise ValueError(
                    f"VectorRetrieve node '{ctx.node_id}': "
                    f"Knowledge Base '{kb_id}' not found."
                )
            embedding_model = kb.embedding_model

        # --- embed the query ---
        provider = get_embedding_provider(embedding_model)
        emb_response = await provider.embed(
            EmbeddingRequest(texts=[query], model=embedding_model)
        )
        query_embedding = emb_response.embeddings[0]

        # --- search ---
        vs = get_vector_store()
        results = await vs.search(
            kb_id,
            query_embedding=query_embedding,
            top_k=top_k,
            score_threshold=score_threshold,
        )

        texts     = [r.text     for r in results]
        scores    = [r.score    for r in results]
        metadatas = [r.metadata for r in results]
        context   = _CONTEXT_SEPARATOR.join(texts) if texts else ""

        return {
            "results":         texts,
            "result_scores":   scores,
            "result_metadata": metadatas,
            "context":         context,
        }
