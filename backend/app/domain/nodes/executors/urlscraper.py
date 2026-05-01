"""
URL Scraper node executor.

Safety limits (always enforced):
  - Single-page only for now (subpage crawling is scaffolded, not implemented)
  - 30-second timeout per HTTP request
  - Max 20 pages hard cap (even when subpage crawling is added)
  - No proxy support yet

Unimplemented features return a clear NotImplementedError.
"""
from __future__ import annotations

import re
from typing import Any, Dict

import httpx

from app.domain.execution.context import NodeExecutionContext
from app.domain.nodes.base import BaseNodeExecutor
from app.integrations.http_safety import validate_public_http_url

_TIMEOUT = 30.0
_MAX_PAGES_HARD_LIMIT = 20


def _strip_html(html: str) -> str:
    """Minimal HTML tag and whitespace stripping — no external parser needed."""
    text = re.sub(r"<[^>]+>", " ", html)
    return re.sub(r"\s+", " ", text).strip()


class UrlScraperExecutor(BaseNodeExecutor):
    """
    Fetches a URL and returns its text content.

    scrapeSubpages and useProxy are validated by the frontend but not yet
    implemented in the executor; enabling either raises NotImplementedError.
    """

    async def execute(self, ctx: NodeExecutionContext) -> Dict[str, Any]:
        url = (ctx.resolved_inputs.get("url") or "").strip()
        if not url:
            raise ValueError("URL Scraper node: 'url' must not be empty.")
        validate_public_http_url(url)

        scrape_subpages = str(ctx.resolved_inputs.get("scrapeSubpages", "false")).lower() == "true"
        use_proxy       = str(ctx.resolved_inputs.get("useProxy", "false")).lower() == "true"

        if scrape_subpages:
            raise NotImplementedError(
                "URL Scraper: subpage crawling is not yet implemented. "
                "Disable 'Scrape Subpages' to scrape the single URL."
            )
        if use_proxy:
            raise NotImplementedError(
                "URL Scraper: proxy support is not yet implemented. "
                "Disable 'Use Proxy' to proceed."
            )

        try:
            async with httpx.AsyncClient(
                timeout=_TIMEOUT,
                follow_redirects=True,
                headers={"User-Agent": "Mozilla/5.0 (compatible; pipeline-bot/1.0)"},
            ) as client:
                resp = await client.get(url)
                resp.raise_for_status()
                raw = resp.text
        except httpx.HTTPStatusError as exc:
            raise RuntimeError(
                f"URL Scraper got HTTP {exc.response.status_code} from {url!r}."
            ) from exc
        except httpx.RequestError as exc:
            raise RuntimeError(
                f"URL Scraper failed to reach {url!r}: {exc}"
            ) from exc

        text = _strip_html(raw)

        return {
            "text": text,
            "pages": url,
        }
