"""
Tavily Search API provider.

Docs: https://docs.tavily.com/docs/python-sdk/tavily-search/api-reference

Requires: TAVILY_API_KEY env var (get one at app.tavily.com)

Search depth:
  basic    — fast, good relevance (default)
  advanced — slower, higher-quality ranking

Topic filters:
  general  — general web search (default)
  news     — news articles and current events
  finance  — financial news and data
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

_API_ENDPOINT = "https://api.tavily.com/search"
_TIMEOUT = 30.0


class TavilySearchProvider(BaseSearchProvider):
    async def search(self, request: SearchRequest) -> SearchResponse:
        if not settings.tavily_api_key:
            raise RuntimeError(
                "Tavily API key is not configured. "
                "Set the TAVILY_API_KEY environment variable."
            )

        body: dict = {
            "api_key": settings.tavily_api_key,
            "query": request.query,
            "max_results": max(1, min(request.max_results, 20)),
            "search_depth": request.search_depth or "basic",
            "topic": request.topic or "general",
            "include_answer": False,
            "include_raw_content": False,
        }

        try:
            async with httpx.AsyncClient(timeout=_TIMEOUT) as client:
                resp = await client.post(_API_ENDPOINT, json=body)
                resp.raise_for_status()
                data = resp.json()
        except httpx.HTTPStatusError as exc:
            raise RuntimeError(
                f"Tavily Search API returned HTTP {exc.response.status_code}: "
                f"{exc.response.text[:300]}"
            ) from exc
        except httpx.RequestError as exc:
            raise RuntimeError(f"Tavily Search request failed: {exc}") from exc

        results = []
        for item in data.get("results", []):
            results.append(
                SearchResult(
                    title=item.get("title", ""),
                    url=item.get("url", ""),
                    snippet=item.get("content", "")[:300],
                )
            )

        return SearchResponse(results=results, provider="tavily")
