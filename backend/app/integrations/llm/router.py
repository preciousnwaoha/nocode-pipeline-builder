"""
LLM provider router.

Maps frontend model display names to their provider instance and ModelConfig.
To add a new provider, append it to _REGISTERED_PROVIDERS.
The lookup table is built once at import time from all registered configs.
"""
from __future__ import annotations

from typing import Dict, List, Tuple

from app.integrations.llm.anthropic import ANTHROPIC_PROVIDER_CONFIG, AnthropicProvider
from app.integrations.llm.base import BaseLLMProvider, ModelConfig, ProviderConfig
from app.integrations.llm.gemini import GEMINI_PROVIDER_CONFIG, GeminiProvider
from app.integrations.llm.openai import OPENAI_PROVIDER_CONFIG, OpenAIProvider
from app.integrations.llm.openrouter import OPENROUTER_PROVIDER_CONFIG, OpenRouterProvider

# ---------------------------------------------------------------------------
# Provider registry — add new providers here
# ---------------------------------------------------------------------------
_REGISTERED_PROVIDERS: List[Tuple[BaseLLMProvider, ProviderConfig]] = [
    (OpenAIProvider(), OPENAI_PROVIDER_CONFIG),
    (AnthropicProvider(), ANTHROPIC_PROVIDER_CONFIG),
    (GeminiProvider(), GEMINI_PROVIDER_CONFIG),
    (OpenRouterProvider(), OPENROUTER_PROVIDER_CONFIG),
]

# display_name → (provider instance, ModelConfig)
_MODEL_LOOKUP: Dict[str, Tuple[BaseLLMProvider, ModelConfig]] = {
    model.display_name: (provider, model)
    for provider, config in _REGISTERED_PROVIDERS
    for model in config.models
}


def get_provider_and_model(display_name: str) -> Tuple[BaseLLMProvider, ModelConfig]:
    """
    Return the provider and ModelConfig for a given frontend model display name.
    Raises ValueError with a helpful message if the model is not recognised.
    """
    entry = _MODEL_LOOKUP.get(display_name)
    if entry is not None:
        return entry
    raise ValueError(
        f"No provider registered for model '{display_name}'. "
        f"Available models: {sorted(_MODEL_LOOKUP.keys())}"
    )


def get_all_provider_configs() -> List[ProviderConfig]:
    """
    Return all registered ProviderConfigs.
    Used by the future GET /providers endpoint to expose available models
    and their capabilities to the frontend.
    """
    return [config for _, config in _REGISTERED_PROVIDERS]
