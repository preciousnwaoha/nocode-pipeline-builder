"""
Embedding provider router.

get_embedding_provider(model_name) returns the correct provider instance
for the given model display name. All OpenAI embedding models route to
OpenAIEmbeddingProvider. Add branches here as new providers are integrated.
"""
from __future__ import annotations

from app.integrations.embeddings.base import BaseEmbeddingProvider
from app.integrations.embeddings.openai import SUPPORTED_MODELS as OPENAI_MODELS, OpenAIEmbeddingProvider

_openai_provider = OpenAIEmbeddingProvider()

# Default model used when a Knowledge Base is created without explicit model selection
DEFAULT_EMBEDDING_MODEL = "text-embedding-3-small"

# All models available for selection in the KnowledgeBase create form
AVAILABLE_EMBEDDING_MODELS: list[str] = [
    "text-embedding-3-small",
    "text-embedding-3-large",
    "text-embedding-ada-002",
]


def get_embedding_provider(model_name: str) -> BaseEmbeddingProvider:
    """
    Return the embedding provider that handles the given model name.
    Raises ValueError for unrecognised models.
    """
    if model_name in OPENAI_MODELS:
        return _openai_provider
    raise ValueError(
        f"No embedding provider registered for model '{model_name}'. "
        f"Available models: {sorted(OPENAI_MODELS)}"
    )
