"""
Brave Search API provider.

Docs: https://api.search.brave.com/app/documentation/web-search/query

Requires: BRAVE_API_KEY env var (get one at api-dashboard.search.brave.com)

Freshness options (omit for no time filter):
  pd  — past day
  pw  — past week
  pm  — past month
  py  — past year

Country: ISO 3166-1 alpha-2 code (e.g. "US", "GB"). Omit for global.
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

_API_ENDPOINT = "https://api.search.brave.com/res/v1/web/search"
_TIMEOUT = 20.0


class BraveSearchProvider(BaseSearchProvider):
    async def search(self, request: SearchRequest) -> SearchResponse:
        if not settings.brave_api_key:
            raise RuntimeError(
                "Brave API key is not configured. "
                "Set the BRAVE_API_KEY environment variable."
            )

        params: dict = {
            "q": request.query,
            "count": max(1, min(request.max_results, 20)),
        }

        if request.freshness:
            params["freshness"] = request.freshness

        if request.country:
            params["country"] = request.country.lower()

        headers = {
            "X-Subscription-Token": settings.brave_api_key,
            "Accept": "application/json",
            "Accept-Encoding": "gzip",
        }

        try:
            async with httpx.AsyncClient(timeout=_TIMEOUT) as client:
                resp = await client.get(_API_ENDPOINT, params=params, headers=headers)
                resp.raise_for_status()
                data = resp.json()
        except httpx.HTTPStatusError as exc:
            raise RuntimeError(
                f"Brave Search API returned HTTP {exc.response.status_code}: "
                f"{exc.response.text[:300]}"
            ) from exc
        except httpx.RequestError as exc:
            raise RuntimeError(f"Brave Search request failed: {exc}") from exc

        raw_results = data.get("web", {}).get("results", [])
        results = []
        for item in raw_results:
            results.append(
                SearchResult(
                    title=item.get("title", ""),
                    url=item.get("url", ""),
                    snippet=item.get("description", ""),
                )
            )

        return SearchResponse(results=results, provider="brave")
