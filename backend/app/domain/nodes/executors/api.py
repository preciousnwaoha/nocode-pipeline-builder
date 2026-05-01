"""
API node executor.

Makes an HTTP request using the configured method, URL, headers, query params,
body, and files. All {{ var }} references are pre-resolved by the engine before
this executor is called.

Resolved-inputs schema:
  method          — GET | POST | PUT | DELETE | PATCH  (required)
  url             — request URL                         (required)
  headers         — [{key, value}]  → request headers
  queryParams     — [{key, value}]  → URL query string
  body            — [{key, value}]  → form body (when bodyRaw is falsy)
  bodyRaw         — bool            → use bodyRawContent instead of body pairs
  bodyRawContent  — str             → raw JSON body string
  files           — [{key, value}]  → multipart file references (scaffold)
"""
from __future__ import annotations

import json
from typing import Any, Dict

import httpx

from app.domain.execution.context import NodeExecutionContext
from app.domain.nodes.base import BaseNodeExecutor
from app.integrations.http_safety import validate_public_http_url
from app.storage.local_files import is_file_ref, open_file_ref

_TIMEOUT = 30.0
_METHODS_WITH_BODY = {"POST", "PUT", "PATCH", "DELETE"}


def _kv_to_dict(rows: Any) -> Dict[str, str]:
    """Convert [{key, value}, ...] → {key: value}, skipping blank keys."""
    if not isinstance(rows, list):
        return {}
    return {
        row["key"]: str(row.get("value", ""))
        for row in rows
        if isinstance(row, dict) and row.get("key")
    }


def _file_rows(rows: Any) -> list[tuple[str, tuple[str, bytes, str]]]:
    if not isinstance(rows, list):
        return []

    result: list[tuple[str, tuple[str, bytes, str]]] = []
    for row in rows:
        if not isinstance(row, dict) or not row.get("key"):
            continue
        value = row.get("value")
        if not is_file_ref(value):
            raise ValueError(
                f"API node: file field {row.get('key')!r} must resolve to a file reference."
            )
        metadata, content = open_file_ref(value)
        result.append((
            str(row["key"]),
            (
                str(metadata.get("filename") or "upload.bin"),
                content,
                str(metadata.get("content_type") or "application/octet-stream"),
            ),
        ))
    return result


class ApiExecutor(BaseNodeExecutor):
    """Executes an HTTP request and returns the response body and status code."""

    async def execute(self, ctx: NodeExecutionContext) -> Dict[str, Any]:
        method = (ctx.resolved_inputs.get("method") or "GET").strip().upper()
        url = (ctx.resolved_inputs.get("url") or "").strip()

        if not url:
            raise ValueError("API node: 'url' is required.")
        validate_public_http_url(url)

        # -- Headers & query params ----------------------------------------
        headers = _kv_to_dict(ctx.resolved_inputs.get("headers")) or None
        params  = _kv_to_dict(ctx.resolved_inputs.get("queryParams")) or None
        file_rows = ctx.resolved_inputs.get("files")
        has_file_rows = isinstance(file_rows, list) and any(
            isinstance(row, dict) and row.get("key") for row in file_rows
        )

        if has_file_rows and method not in _METHODS_WITH_BODY:
            raise ValueError("API node: multipart files are only supported for POST, PUT, PATCH, or DELETE.")

        # -- Request body ---------------------------------------------------
        json_body  = None
        form_data  = None
        multipart_files = None

        if method in _METHODS_WITH_BODY:
            body_raw = ctx.resolved_inputs.get("bodyRaw")
            use_raw  = body_raw is True or str(body_raw).lower() in ("true", "yes", "1")

            if use_raw:
                if has_file_rows:
                    raise ValueError(
                        "API node: raw JSON body cannot be combined with multipart files."
                    )
                raw_content = (ctx.resolved_inputs.get("bodyRawContent") or "").strip()
                if raw_content:
                    try:
                        json_body = json.loads(raw_content)
                    except json.JSONDecodeError as exc:
                        raise ValueError(
                            f"API node: bodyRawContent is not valid JSON — {exc}"
                        ) from exc
            else:
                form_data = _kv_to_dict(ctx.resolved_inputs.get("body")) or None
                multipart_files = _file_rows(file_rows) or None

        # -- Execute --------------------------------------------------------
        try:
            async with httpx.AsyncClient(timeout=_TIMEOUT, follow_redirects=True) as client:
                resp = await client.request(
                    method=method,
                    url=url,
                    headers=headers,
                    params=params,
                    json=json_body,
                    data=form_data,
                    files=multipart_files,
                )
        except httpx.RequestError as exc:
            raise RuntimeError(f"API request failed: {exc}") from exc

        # -- Normalise response ---------------------------------------------
        try:
            parsed = resp.json()
            response_body = json.dumps(parsed, indent=2, ensure_ascii=False)
        except Exception:
            response_body = resp.text

        return {
            "response":    response_body,
            "status_code": str(resp.status_code),
        }
