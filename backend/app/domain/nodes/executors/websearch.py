from __future__ import annotations

from typing import Any, Dict

from app.domain.execution.context import NodeExecutionContext
from app.domain.nodes.base import BaseNodeExecutor
from app.integrations.search.base import SearchRequest
from app.integrations.search.router import DEFAULT_PROVIDER, get_search_provider


class WebSearchExecutor(BaseNodeExecutor):
    """Executes a web search via the configured provider (default: exa)."""

    async def execute(self, ctx: NodeExecutionContext) -> Dict[str, Any]:
        query = (ctx.resolved_inputs.get("query") or "").strip()
        if not query:
            raise ValueError("Web Search node: 'query' must not be empty.")

        provider_name = ctx.resolved_inputs.get("provider") or DEFAULT_PROVIDER
        max_results_raw = ctx.resolved_inputs.get("maxResults", 5)
        try:
            max_results = max(1, min(int(max_results_raw), 20))
        except (TypeError, ValueError):
            max_results = 5

        request = SearchRequest(
            query=query,
            max_results=max_results,
            # Exa-specific
            search_type=ctx.resolved_inputs.get("searchType") or None,
            category=ctx.resolved_inputs.get("category") or None,
            # Tavily-specific
            search_depth=ctx.resolved_inputs.get("searchDepth") or None,
            topic=ctx.resolved_inputs.get("topic") or None,
            # Brave-specific
            freshness=ctx.resolved_inputs.get("freshness") or None,
            country=ctx.resolved_inputs.get("country") or None,
        )

        provider = get_search_provider(provider_name)
        response = await provider.search(request)

        return {
            "results": response.formatted_text,
            "result_snippets": [r.snippet for r in response.results],
            "result_urls": [r.url for r in response.results],
        }
