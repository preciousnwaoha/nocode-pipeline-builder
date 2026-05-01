"""
Search provider abstraction layer.

Add new providers by subclassing BaseSearchProvider and registering them
in router.py. The executor only talks to this interface.
"""
from __future__ import annotations

from abc import ABC, abstractmethod
from dataclasses import dataclass, field
from typing import List, Optional


@dataclass
class SearchRequest:
    query: str
    max_results: int = 5
    # Exa-specific
    search_type: Optional[str] = None    # auto|neural|fast|instant|deep-lite|deep|deep-reasoning
    category: Optional[str] = None       # company|people|research paper|news|personal site|financial report
    # Tavily-specific
    search_depth: Optional[str] = None   # basic|advanced
    topic: Optional[str] = None          # general|news|finance
    # Brave-specific
    freshness: Optional[str] = None      # pd|pw|pm|py (past day/week/month/year)
    country: Optional[str] = None        # ISO 3166-1 alpha-2 country code


@dataclass
class SearchResult:
    title: str
    url: str
    snippet: str


@dataclass
class SearchResponse:
    results: List[SearchResult]
    provider: str

    @property
    def formatted_text(self) -> str:
        """
        Format results as numbered plain-text — ready to inject into LLM prompts.

        Example:
            1. Title of result
               Snippet text here.
               https://example.com
        """
        if not self.results:
            return "(no results)"
        lines: List[str] = []
        for i, r in enumerate(self.results, 1):
            lines.append(f"{i}. {r.title}")
            if r.snippet:
                lines.append(f"   {r.snippet}")
            lines.append(f"   {r.url}")
        return "\n".join(lines)


class BaseSearchProvider(ABC):
    """Every search provider must implement async search()."""

    @abstractmethod
    async def search(self, request: SearchRequest) -> SearchResponse:
        ...
