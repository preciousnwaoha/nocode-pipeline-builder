"""
Tests for the API node: validation and executor.
"""
import json
import pytest
from unittest.mock import AsyncMock, MagicMock, patch
from fastapi.testclient import TestClient

from app.domain.execution.context import NodeExecutionContext


# ---------------------------------------------------------------------------
# Helpers
# ---------------------------------------------------------------------------

def _make_mock_http(status=200, json_body=None, text="ok"):
    mock_resp = MagicMock()
    mock_resp.status_code = status
    if json_body is not None:
        mock_resp.json.return_value = json_body
        mock_resp.text = json.dumps(json_body)
    else:
        mock_resp.json.side_effect = ValueError("not json")
        mock_resp.text = text

    mock_client = AsyncMock()
    mock_client.__aenter__ = AsyncMock(return_value=mock_client)
    mock_client.__aexit__ = AsyncMock(return_value=False)
    mock_client.request = AsyncMock(return_value=mock_resp)
    return mock_client


# ---------------------------------------------------------------------------
# Schema validation
# ---------------------------------------------------------------------------


def test_api_missing_url_rejected(client: TestClient):
    payload = {
        "nodes": [
            {"id": "api_0", "type": "default", "data": {"nodeType": "api", "method": "GET"}},
        ],
        "edges": [],
    }
    body = client.post("/workflows/validate", json=payload).json()
    assert body["is_valid"] is False
    codes = [e["code"] for e in body["errors"]]
    assert "missing_required_field" in codes


def test_api_invalid_url_scheme_rejected(client: TestClient):
    payload = {
        "nodes": [
            {"id": "api_0", "type": "default", "data": {
                "nodeType": "api", "method": "GET", "url": "ftp://bad.url",
            }},
        ],
        "edges": [],
    }
    body = client.post("/workflows/validate", json=payload).json()
    assert body["is_valid"] is False
    codes = [e["code"] for e in body["errors"]]
    assert "invalid_url" in codes


def test_api_invalid_method_rejected(client: TestClient):
    payload = {
        "nodes": [
            {"id": "api_0", "type": "default", "data": {
                "nodeType": "api", "method": "TRACE", "url": "https://example.com",
            }},
        ],
        "edges": [],
    }
    body = client.post("/workflows/validate", json=payload).json()
    assert body["is_valid"] is False
    codes = [e["code"] for e in body["errors"]]
    assert "invalid_enum_value" in codes


def test_api_valid_get_passes_validation(client: TestClient):
    payload = {
        "nodes": [
            {"id": "api_0", "type": "default", "data": {
                "nodeType": "api", "method": "GET", "url": "https://example.com",
            }},
        ],
        "edges": [],
    }
    body = client.post("/workflows/validate", json=payload).json()
    assert body["is_valid"] is True


# ---------------------------------------------------------------------------
# Executor — unit tests
# ---------------------------------------------------------------------------


@pytest.mark.asyncio
async def test_api_executor_get_request_returns_response_and_status():
    from app.domain.nodes.executors.api import ApiExecutor

    mock_client = _make_mock_http(status=200, json_body={"hello": "world"})
    with patch("app.domain.nodes.executors.api.httpx.AsyncClient", return_value=mock_client):
        ctx = NodeExecutionContext(
            run_id="r", node_id="api_0", node_type="api", config={},
            resolved_inputs={"method": "GET", "url": "https://example.com/data"},
        )
        result = await ApiExecutor().execute(ctx)

    assert result["status_code"] == "200"
    assert "hello" in result["response"]


@pytest.mark.asyncio
async def test_api_executor_passes_headers():
    from app.domain.nodes.executors.api import ApiExecutor

    mock_client = _make_mock_http()
    with patch("app.domain.nodes.executors.api.httpx.AsyncClient", return_value=mock_client):
        ctx = NodeExecutionContext(
            run_id="r", node_id="api_0", node_type="api", config={},
            resolved_inputs={
                "method": "GET",
                "url": "https://example.com",
                "headers": [{"key": "Authorization", "value": "Bearer token123"}],
            },
        )
        await ApiExecutor().execute(ctx)

    kw = mock_client.request.call_args.kwargs
    assert kw["headers"] == {"Authorization": "Bearer token123"}


@pytest.mark.asyncio
async def test_api_executor_passes_query_params():
    from app.domain.nodes.executors.api import ApiExecutor

    mock_client = _make_mock_http()
    with patch("app.domain.nodes.executors.api.httpx.AsyncClient", return_value=mock_client):
        ctx = NodeExecutionContext(
            run_id="r", node_id="api_0", node_type="api", config={},
            resolved_inputs={
                "method": "GET",
                "url": "https://example.com",
                "queryParams": [{"key": "q", "value": "python"}, {"key": "page", "value": "1"}],
            },
        )
        await ApiExecutor().execute(ctx)

    kw = mock_client.request.call_args.kwargs
    assert kw["params"] == {"q": "python", "page": "1"}


@pytest.mark.asyncio
async def test_api_executor_post_form_body():
    from app.domain.nodes.executors.api import ApiExecutor

    mock_client = _make_mock_http(status=201, text="Created")
    with patch("app.domain.nodes.executors.api.httpx.AsyncClient", return_value=mock_client):
        ctx = NodeExecutionContext(
            run_id="r", node_id="api_0", node_type="api", config={},
            resolved_inputs={
                "method": "POST",
                "url": "https://example.com/items",
                "body": [{"key": "name", "value": "Test"}, {"key": "qty", "value": "5"}],
            },
        )
        result = await ApiExecutor().execute(ctx)

    kw = mock_client.request.call_args.kwargs
    assert kw["data"] == {"name": "Test", "qty": "5"}
    assert kw["json"] is None
    assert result["status_code"] == "201"


@pytest.mark.asyncio
async def test_api_executor_post_raw_json():
    from app.domain.nodes.executors.api import ApiExecutor

    mock_client = _make_mock_http(json_body={"ok": True})
    with patch("app.domain.nodes.executors.api.httpx.AsyncClient", return_value=mock_client):
        ctx = NodeExecutionContext(
            run_id="r", node_id="api_0", node_type="api", config={},
            resolved_inputs={
                "method": "POST",
                "url": "https://example.com/data",
                "bodyRaw": True,
                "bodyRawContent": '{"name": "Alice", "age": 30}',
            },
        )
        await ApiExecutor().execute(ctx)

    kw = mock_client.request.call_args.kwargs
    assert kw["json"] == {"name": "Alice", "age": 30}
    assert kw["data"] is None


@pytest.mark.asyncio
async def test_api_executor_missing_url_raises():
    from app.domain.nodes.executors.api import ApiExecutor

    ctx = NodeExecutionContext(
        run_id="r", node_id="api_0", node_type="api", config={},
        resolved_inputs={"method": "GET", "url": ""},
    )
    with pytest.raises(ValueError, match="url"):
        await ApiExecutor().execute(ctx)


@pytest.mark.asyncio
async def test_api_executor_invalid_raw_json_raises():
    from app.domain.nodes.executors.api import ApiExecutor

    ctx = NodeExecutionContext(
        run_id="r", node_id="api_0", node_type="api", config={},
        resolved_inputs={
            "method": "POST",
            "url": "https://example.com",
            "bodyRaw": True,
            "bodyRawContent": "not-valid-json{",
        },
    )
    with pytest.raises(ValueError, match="JSON"):
        await ApiExecutor().execute(ctx)


@pytest.mark.asyncio
async def test_api_executor_network_error_raises_runtime_error():
    import httpx
    from app.domain.nodes.executors.api import ApiExecutor

    mock_client = AsyncMock()
    mock_client.__aenter__ = AsyncMock(return_value=mock_client)
    mock_client.__aexit__ = AsyncMock(return_value=False)
    mock_client.request = AsyncMock(side_effect=httpx.RequestError("Connection refused"))

    with patch("app.domain.nodes.executors.api.httpx.AsyncClient", return_value=mock_client):
        ctx = NodeExecutionContext(
            run_id="r", node_id="api_0", node_type="api", config={},
            resolved_inputs={"method": "GET", "url": "https://bad.host"},
        )
        with pytest.raises(RuntimeError, match="API request failed"):
            await ApiExecutor().execute(ctx)


@pytest.mark.asyncio
async def test_api_executor_skips_blank_keys():
    """Rows with empty keys should be ignored."""
    from app.domain.nodes.executors.api import ApiExecutor

    mock_client = _make_mock_http()
    with patch("app.domain.nodes.executors.api.httpx.AsyncClient", return_value=mock_client):
        ctx = NodeExecutionContext(
            run_id="r", node_id="api_0", node_type="api", config={},
            resolved_inputs={
                "method": "GET",
                "url": "https://example.com",
                "headers": [
                    {"key": "", "value": "ignored"},
                    {"key": "X-Custom", "value": "present"},
                ],
            },
        )
        await ApiExecutor().execute(ctx)

    kw = mock_client.request.call_args.kwargs
    assert kw["headers"] == {"X-Custom": "present"}


# ---------------------------------------------------------------------------
# Full pipeline: input → api → output (mocked HTTP)
# ---------------------------------------------------------------------------


def test_full_api_pipeline(client: TestClient):
    mock_resp = MagicMock()
    mock_resp.status_code = 200
    mock_resp.json.return_value = {"message": "hello pipeline"}
    mock_resp.text = '{"message": "hello pipeline"}'

    mock_client = AsyncMock()
    mock_client.__aenter__ = AsyncMock(return_value=mock_client)
    mock_client.__aexit__ = AsyncMock(return_value=False)
    mock_client.request = AsyncMock(return_value=mock_resp)

    with patch("app.domain.nodes.executors.api.httpx.AsyncClient", return_value=mock_client):
        payload = {
            "nodes": [
                {
                    "id": "input_0", "type": "default",
                    "data": {"nodeType": "input", "inputType": "Text Field", "text": "https://api.example.com/greet"},
                },
                {
                    "id": "api_0", "type": "default",
                    "data": {"nodeType": "api", "method": "GET", "url": "{{ input_0.text }}"},
                },
                {
                    "id": "output_0", "type": "default",
                    "data": {"nodeType": "output", "outputValue": "{{ api_0.response }}", "outputType": "Text"},
                },
            ],
            "edges": [
                {"source": "input_0", "target": "api_0"},
                {"source": "api_0", "target": "output_0"},
            ],
        }
        body = client.post("/workflows/run", json=payload).json()

    assert body["is_success"] is True, body.get("error")
    assert "hello pipeline" in body["final_outputs"]["output_0"]["value"]

    # Verify the URL variable was resolved
    call_kwargs = mock_client.request.call_args.kwargs
    assert call_kwargs["url"] == "https://api.example.com/greet"
