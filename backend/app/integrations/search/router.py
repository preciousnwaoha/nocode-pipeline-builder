"""
Search provider registry.

Add new providers here. The executor calls get_search_provider(name) and
receives a ready-to-use provider instance.

Default provider: exa
"""
from __future__ import annotations

from app.integrations.search.base import BaseSearchProvider
from app.integrations.search.exa import ExaSearchProvider
from app.integrations.search.tavily import TavilySearchProvider
from app.integrations.search.brave import BraveSearchProvider

_PROVIDERS: dict[str, BaseSearchProvider] = {
    "exa": ExaSearchProvider(),
    "tavily": TavilySearchProvider(),
    "brave": BraveSearchProvider(),
    # google: disabled — requires Custom Search Engine ID setup
    # Re-enable by importing GoogleSearchProvider and adding it here.
}

DEFAULT_PROVIDER = "exa"


def get_search_provider(name: str) -> BaseSearchProvider:
    provider = _PROVIDERS.get(name)
    if provider is None:
        supported = ", ".join(f'"{k}"' for k in _PROVIDERS)
        raise ValueError(
            f'Unknown search provider "{name}". Supported: {supported}.'
        )
    return provider


def get_supported_providers() -> list[str]:
    return list(_PROVIDERS.keys())
