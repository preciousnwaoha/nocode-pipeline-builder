"""
Shared contracts for all LLM provider integrations.

ModelCapabilities  — declares what a model can do (chat, image, audio, etc.)
ModelConfig        — per-model settings: API ID, display name, capabilities, defaults
ProviderConfig     — per-provider settings: name, models, API key env var
LLMRequest         — normalised input to any provider (already variable-resolved)
LLMResponse        — normalised output from any provider
LLMUsage           — token counts for cost tracking
LLMStreamChunk     — one streamed token fragment
BaseLLMProvider    — abstract interface every provider must implement

Only the `chat` capability is wired up in this implementation. The structures
are designed so adding image/audio/transcription/realtime capabilities later
requires no changes here — just new providers and executor branches.
"""
from __future__ import annotations

from abc import ABC, abstractmethod
from dataclasses import dataclass, field
from typing import AsyncGenerator, List, Optional


@dataclass
class ModelCapabilities:
    """
    Declares what a model supports. Drives which input/output fields the
    frontend shows for the LLM node when this model is selected.

    chat          → system prompt + user prompt in, text response out
    image         → text prompt in, image URL out
    transcription → audio file in, transcript text out
    audio         → text in, audio file out
    realtime      → streaming bidirectional (future)
    """
    chat: bool = False
    image: bool = False
    transcription: bool = False
    audio: bool = False
    realtime: bool = False


@dataclass
class ModelConfig:
    """Settings for one specific model within a provider."""
    api_id: str              # The model ID sent to the provider's API
    display_name: str        # The name shown in the frontend dropdown
    capabilities: ModelCapabilities
    default_temperature: float = 0.7
    max_output_tokens: Optional[int] = None


@dataclass
class ProviderConfig:
    """
    Everything known about a provider at configuration time.
    Used by the router to build model lookups and by future /providers endpoints
    to tell the frontend what models and capabilities are available.
    """
    name: str                # e.g. "openai" — used as a stable identifier
    display_name: str        # e.g. "OpenAI" — shown in the UI
    models: List[ModelConfig]
    api_key_env_var: str     # e.g. "OPENAI_API_KEY"


@dataclass
class LLMRequest:
    """
    Normalised request sent to any provider.
    By the time this reaches a provider, all {{ var }} references in system/prompt
    have already been resolved by the execution engine.
    """
    model: str               # frontend display_name (e.g. "gpt-4o", "claude-sonnet-4-6")
    system: str
    prompt: str
    temperature: Optional[float] = None   # None → use model's default_temperature
    max_tokens: Optional[int] = None      # None → use model's max_output_tokens


@dataclass
class LLMUsage:
    input_tokens: int
    output_tokens: int


@dataclass
class LLMResponse:
    content: str
    model: str               # actual API model ID used
    usage: LLMUsage


@dataclass
class LLMStreamChunk:
    """One fragment from a streaming completion."""
    token: str
    is_final: bool = False
    usage: Optional[LLMUsage] = None  # populated only on the final chunk


class BaseLLMProvider(ABC):
    def __init__(self, config: ProviderConfig) -> None:
        self._config = config

    @property
    def config(self) -> ProviderConfig:
        return self._config

    @abstractmethod
    async def complete(self, request: LLMRequest) -> LLMResponse:
        """
        Execute a chat completion. Raises RuntimeError if the API key is missing,
        or re-raises SDK errors with added context.
        """
        ...

    async def stream_complete(
        self, request: LLMRequest
    ) -> AsyncGenerator[LLMStreamChunk, None]:
        """
        Async generator yielding LLMStreamChunk objects.

        Default implementation: calls complete() and yields the full response as
        a single final chunk. Providers that support real token streaming override
        this method to yield tokens as they arrive.
        """
        response = await self.complete(request)
        yield LLMStreamChunk(token=response.content, is_final=True, usage=response.usage)
