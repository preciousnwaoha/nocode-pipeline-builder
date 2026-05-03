"""
Shared contracts for embedding provider integrations.

BaseEmbeddingProvider — abstract interface all providers implement
EmbeddingRequest      — normalised input (list of texts + model name)
EmbeddingResponse     — normalised output (parallel list of float vectors + usage)

The interface is intentionally minimal: embeddings are stateless transformations.
Providers that support batching should handle it internally.
"""
from __future__ import annotations

from abc import ABC, abstractmethod
from dataclasses import dataclass, field
from typing import List


@dataclass
class EmbeddingRequest:
    texts: List[str]          # texts to embed — batch in one call where possible
    model: str                # provider model name, e.g. "text-embedding-3-small"


@dataclass
class EmbeddingResponse:
    embeddings: List[List[float]]   # parallel list — embeddings[i] corresponds to texts[i]
    model: str                      # actual model ID used
    usage_tokens: int               # total tokens consumed across all texts


class BaseEmbeddingProvider(ABC):
    @abstractmethod
    async def embed(self, request: EmbeddingRequest) -> EmbeddingResponse:
        """
        Embed a batch of texts. Returns one float vector per input text.
        Raises RuntimeError if the API key is missing or the call fails.
        """
        ...
