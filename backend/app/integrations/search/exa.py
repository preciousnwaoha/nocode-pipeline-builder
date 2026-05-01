"""
Exa Search API provider.

Docs: https://docs.exa.ai/reference/search-api-guide-for-coding-agents

Requires: EXA_API_KEY env var (get one at dashboard.exa.ai)

Search types:
  auto          — balanced speed and quality (default)
  neural        — pure neural / semantic search
  fast          — low latency, optimised models
  instant       — minimal latency for real-time applications
  deep-lite     — lightweight synthesis, reduced latency
  deep          — multi-step reasoning across many sources (~4–15 s)
  deep-reasoning — maximum reasoning depth (~12–40 s)

Categories (omit for general web search):
  company | people | research paper | news | personal site | financial report
"""
from __future__ import annotations

import httpx

from app.core.config import settings
from app.integrations.search.base import (
    BaseSearchProvider,
    SearchRequest,
    SearchResponse,
    SearchResult,
)

_API_ENDPOINT = "https://api.exa.ai/search"
_TIMEOUT = 60.0  # deep/deep-reasoning can take up to 40 s

# Exa valid category names (empty / "general" → omit the field entirely)
_VALID_CATEGORIES = {
    "company", "people", "research paper", "news",
    "personal site", "financial report",
}


class ExaSearchProvider(BaseSearchProvider):
    async def search(self, request: SearchRequest) -> SearchResponse:
        if not settings.exa_api_key:
            raise RuntimeError(
                "Exa API key is not configured. "
                "Set the EXA_API_KEY environment variable."
            )

        body: dict = {
            "query": request.query,
            "numResults": max(1, min(request.max_results, 100)),
            "contents": {"highlights": True},
        }

        if request.search_type:
            body["type"] = request.search_type

        # Only pass category if it's a valid Exa category (not 'general')
        if request.category and request.category in _VALID_CATEGORIES:
            body["category"] = request.category

        headers = {
            "x-api-key": settings.exa_api_key,
            "content-type": "application/json",
        }

        try:
            async with httpx.AsyncClient(timeout=_TIMEOUT) as client:
                resp = await client.post(_API_ENDPOINT, json=body, headers=headers)
                resp.raise_for_status()
                data = resp.json()
        except httpx.HTTPStatusError as exc:
            raise RuntimeError(
                f"Exa Search API returned HTTP {exc.response.status_code}: "
                f"{exc.response.text[:300]}"
            ) from exc
        except httpx.RequestError as exc:
            raise RuntimeError(f"Exa Search request failed: {exc}") from exc

        results = []
        for item in data.get("results", []):
            # Highlights are a list of query-relevant excerpts; join the first two.
            highlights = item.get("highlights") or []
            snippet = "  ".join(highlights[:2])
            results.append(
                SearchResult(
                    title=item.get("title", ""),
                    url=item.get("url", ""),
                    snippet=snippet,
                )
            )

        return SearchResponse(results=results, provider="exa")
