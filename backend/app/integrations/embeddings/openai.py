"""
OpenAI embedding provider.

Supported models:
  text-embedding-3-small  — 1536 dimensions, recommended default (cost-efficient)
  text-embedding-3-large  — 3072 dimensions, higher accuracy
  text-embedding-ada-002  — 1536 dimensions, legacy

Uses the same AsyncOpenAI client as the LLM provider, falling back to
openai_api_key when a dedicated openai_embedding_key is not set.
"""
from __future__ import annotations

from app.integrations.embeddings.base import (
    BaseEmbeddingProvider,
    EmbeddingRequest,
    EmbeddingResponse,
)

SUPPORTED_MODELS = frozenset({
    "text-embedding-3-small",
    "text-embedding-3-large",
    "text-embedding-ada-002",
})


class OpenAIEmbeddingProvider(BaseEmbeddingProvider):
    async def embed(self, request: EmbeddingRequest) -> EmbeddingResponse:
        from openai import AsyncOpenAI
        from app.core.config import settings

        api_key = settings.openai_embedding_key or settings.openai_api_key
        if not api_key:
            raise RuntimeError(
                "OpenAI embedding provider: OPENAI_API_KEY (or OPENAI_EMBEDDING_KEY) "
                "is not configured."
            )

        client = AsyncOpenAI(api_key=api_key)

        try:
            response = await client.embeddings.create(
                model=request.model,
                input=request.texts,
            )
        except Exception as exc:
            raise RuntimeError(f"OpenAI embeddings request failed: {exc}") from exc

        embeddings = [item.embedding for item in response.data]
        usage_tokens = response.usage.total_tokens if response.usage else 0

        return EmbeddingResponse(
            embeddings=embeddings,
            model=response.model,
            usage_tokens=usage_tokens,
        )
