from __future__ import annotations

from unittest.mock import AsyncMock, MagicMock, patch

import pytest
from fastapi.testclient import TestClient

from app.domain.execution.context import NodeExecutionContext


def test_upload_file_returns_file_reference(client: TestClient):
    response = client.post(
        "/files/upload",
        files={"file": ("hello.txt", b"hello world", "text/plain")},
    )
    assert response.status_code == 200
    file_ref = response.json()["file"]
    assert file_ref["kind"] == "file_ref"
    assert file_ref["filename"] == "hello.txt"
    assert file_ref["content_type"] == "text/plain"
    assert file_ref["size"] == 11


def test_file_loader_upload_mode_extracts_text(client: TestClient):
    upload = client.post(
        "/files/upload",
        files={"file": ("notes.txt", b"pipeline notes", "text/plain")},
    ).json()["file"]

    payload = {
        "nodes": [
            {
                "id": "file_0",
                "type": "default",
                "data": {
                    "nodeType": "fileLoader",
                    "sourceMode": "upload",
                    "fileInputMode": "upload",
                    "file": upload,
                    "processAsText": True,
                },
            },
            {
                "id": "output_0",
                "type": "default",
                "data": {
                    "nodeType": "output",
                    "outputValue": "{{ file_0.processed_text }}",
                    "outputType": "Text",
                },
            },
        ],
        "edges": [{"source": "file_0", "target": "output_0"}],
    }

    body = client.post("/workflows/run", json=payload).json()
    assert body["is_success"] is True, body.get("error")
    assert body["final_outputs"]["output_0"]["value"] == "pipeline notes"


def test_file_loader_missing_active_upload_file_rejected(client: TestClient):
    payload = {
        "nodes": [
            {
                "id": "file_0",
                "type": "default",
                "data": {
                    "nodeType": "fileLoader",
                    "sourceMode": "upload",
                    "fileInputMode": "upload",
                },
            },
        ],
        "edges": [],
    }
    body = client.post("/workflows/validate", json=payload).json()
    assert body["is_valid"] is False
    assert "missing_required_field" in [e["code"] for e in body["errors"]]


@pytest.mark.asyncio
async def test_api_executor_sends_multipart_file():
    from app.domain.nodes.executors.api import ApiExecutor

    mock_resp = MagicMock()
    mock_resp.status_code = 200
    mock_resp.json.side_effect = ValueError("not json")
    mock_resp.text = "uploaded"

    mock_client = AsyncMock()
    mock_client.__aenter__ = AsyncMock(return_value=mock_client)
    mock_client.__aexit__ = AsyncMock(return_value=False)
    mock_client.request = AsyncMock(return_value=mock_resp)

    file_ref = {"kind": "file_ref", "storage_key": "k", "filename": "a.txt"}
    with (
        patch("app.domain.nodes.executors.api.httpx.AsyncClient", return_value=mock_client),
        patch(
            "app.domain.nodes.executors.api.open_file_ref",
            return_value=(
                {"filename": "a.txt", "content_type": "text/plain", "storage_key": "k"},
                b"abc",
            ),
        ),
    ):
        ctx = NodeExecutionContext(
            run_id="r",
            node_id="api_0",
            node_type="api",
            config={},
            resolved_inputs={
                "method": "POST",
                "url": "https://example.com/upload",
                "body": [{"key": "name", "value": "demo"}],
                "files": [{"key": "file", "value": file_ref}],
            },
        )
        result = await ApiExecutor().execute(ctx)

    assert result["response"] == "uploaded"
    kwargs = mock_client.request.call_args.kwargs
    assert kwargs["data"] == {"name": "demo"}
    assert kwargs["files"] == [("file", ("a.txt", b"abc", "text/plain"))]


@pytest.mark.asyncio
async def test_api_executor_rejects_get_with_files():
    from app.domain.nodes.executors.api import ApiExecutor

    ctx = NodeExecutionContext(
        run_id="r",
        node_id="api_0",
        node_type="api",
        config={},
        resolved_inputs={
            "method": "GET",
            "url": "https://example.com/upload",
            "files": [{"key": "file", "value": {"kind": "file_ref", "storage_key": "k"}}],
        },
    )
    with pytest.raises(ValueError, match="multipart files"):
        await ApiExecutor().execute(ctx)


@pytest.mark.asyncio
async def test_api_executor_rejects_raw_json_with_files():
    from app.domain.nodes.executors.api import ApiExecutor

    ctx = NodeExecutionContext(
        run_id="r",
        node_id="api_0",
        node_type="api",
        config={},
        resolved_inputs={
            "method": "POST",
            "url": "https://example.com/upload",
            "bodyRaw": True,
            "bodyRawContent": "{}",
            "files": [{"key": "file", "value": {"kind": "file_ref", "storage_key": "k"}}],
        },
    )
    with pytest.raises(ValueError, match="raw JSON"):
        await ApiExecutor().execute(ctx)


@pytest.mark.asyncio
async def test_api_executor_rejects_non_file_ref_file_value():
    from app.domain.nodes.executors.api import ApiExecutor

    ctx = NodeExecutionContext(
        run_id="r",
        node_id="api_0",
        node_type="api",
        config={},
        resolved_inputs={
            "method": "POST",
            "url": "https://example.com/upload",
            "files": [{"key": "file", "value": "not a file"}],
        },
    )
    with pytest.raises(ValueError, match="file reference"):
        await ApiExecutor().execute(ctx)


def test_api_private_url_rejected_by_validation_or_execution(client: TestClient):
    payload = {
        "nodes": [
            {
                "id": "api_0",
                "type": "default",
                "data": {"nodeType": "api", "method": "GET", "url": "http://127.0.0.1:8080"},
            },
        ],
        "edges": [],
    }
    body = client.post("/workflows/run", json=payload).json()
    assert body["is_success"] is False
    assert "not allowed" in body["error"]


def test_url_scraper_private_url_rejected(client: TestClient):
    payload = {
        "nodes": [
            {
                "id": "scrape_0",
                "type": "default",
                "data": {"nodeType": "urlScraper", "url": "http://169.254.169.254/latest/meta-data"},
            },
        ],
        "edges": [],
    }
    body = client.post("/workflows/run", json=payload).json()
    assert body["is_success"] is False
    assert "not allowed" in body["error"]
