"""
Google Custom Search JSON API provider.

Requires two env vars:
  GOOGLE_API_KEY            — Google Cloud API key with Custom Search enabled
  GOOGLE_SEARCH_ENGINE_ID   — Programmable Search Engine ID (cx parameter)

Free tier: 100 queries / day.
Max results per request: 10 (Google API hard limit).

Docs: https://developers.google.com/custom-search/v1/overview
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

_API_ENDPOINT = "https://www.googleapis.com/customsearch/v1"
_TIMEOUT = 30.0


class GoogleSearchProvider(BaseSearchProvider):
    async def search(self, request: SearchRequest) -> SearchResponse:
        if not settings.google_api_key:
            raise RuntimeError(
                "Google API key is not configured. "
                "Set the GOOGLE_API_KEY environment variable."
            )
        if not settings.google_search_engine_id:
            raise RuntimeError(
                "Google Search Engine ID is not configured. "
                "Set the GOOGLE_SEARCH_ENGINE_ID environment variable."
            )

        num = max(1, min(request.max_results, 10))  # Google caps at 10 per request

        params = {
            "key": settings.google_api_key,
            "cx": settings.google_search_engine_id,
            "q": request.query,
            "num": num,
        }

        try:
            async with httpx.AsyncClient(timeout=_TIMEOUT) as client:
                resp = await client.get(_API_ENDPOINT, params=params)
                resp.raise_for_status()
                data = resp.json()
        except httpx.HTTPStatusError as exc:
            raise RuntimeError(
                f"Google Search API returned HTTP {exc.response.status_code}: "
                f"{exc.response.text[:200]}"
            ) from exc
        except httpx.RequestError as exc:
            raise RuntimeError(f"Google Search request failed: {exc}") from exc

        items = data.get("items", [])
        results = [
            SearchResult(
                title=item.get("title", ""),
                url=item.get("link", ""),
                snippet=item.get("snippet", ""),
            )
            for item in items
        ]
        return SearchResponse(results=results, provider="google")
