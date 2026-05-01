"""
Tests for the Web Search node: Exa, Tavily, and Brave providers.

Unit tests mock provider.search() — no real API keys required.
"""
import pytest
from unittest.mock import AsyncMock, MagicMock, patch
from fastapi.testclient import TestClient

from app.integrations.search.base import SearchRequest, SearchResponse, SearchResult
from app.integrations.search.router import get_search_provider, get_supported_providers


# ---------------------------------------------------------------------------
# Provider registry
# ---------------------------------------------------------------------------


def test_all_three_providers_registered():
    providers = get_supported_providers()
    assert "exa" in providers
    assert "tavily" in providers
    assert "brave" in providers


def test_google_not_in_registry():
    providers = get_supported_providers()
    assert "google" not in providers


def test_get_search_provider_returns_exa():
    provider = get_search_provider("exa")
    assert provider is not None


def test_get_search_provider_unknown_raises_value_error():
    with pytest.raises(ValueError, match="bing"):
        get_search_provider("bing")


def test_get_search_provider_unknown_error_lists_supported():
    with pytest.raises(ValueError) as exc_info:
        get_search_provider("unknown-provider-xyz")
    # Should list the supported providers in the error message
    assert "exa" in str(exc_info.value)


# ---------------------------------------------------------------------------
# Validation: provider enum in WebSearch spec
# ---------------------------------------------------------------------------


def test_invalid_provider_enum_rejected_by_validation(client: TestClient):
    """Passing an unknown provider value should fail spec validation."""
    payload = {
        "nodes": [
            {
                "id": "search_0",
                "type": "default",
                "data": {
                    "nodeType": "webSearch",
                    "query": "cats",
                    "provider": "bing",  # not in enum_values
                },
            }
        ],
        "edges": [],
    }
    body = client.post("/workflows/validate", json=payload).json()
    assert body["is_valid"] is False
    codes = [e["code"] for e in body["errors"]]
    assert "invalid_enum_value" in codes


def test_valid_provider_exa_passes_validation(client: TestClient):
    payload = {
        "nodes": [
            {
                "id": "search_0",
                "type": "default",
                "data": {"nodeType": "webSearch", "query": "cats", "provider": "exa"},
            }
        ],
        "edges": [],
    }
    body = client.post("/workflows/validate", json=payload).json()
    assert body["is_valid"] is True


def test_valid_provider_tavily_passes_validation(client: TestClient):
    payload = {
        "nodes": [
            {
                "id": "search_0",
                "type": "default",
                "data": {"nodeType": "webSearch", "query": "cats", "provider": "tavily"},
            }
        ],
        "edges": [],
    }
    body = client.post("/workflows/validate", json=payload).json()
    assert body["is_valid"] is True


def test_valid_provider_brave_passes_validation(client: TestClient):
    payload = {
        "nodes": [
            {
                "id": "search_0",
                "type": "default",
                "data": {"nodeType": "webSearch", "query": "cats", "provider": "brave"},
            }
        ],
        "edges": [],
    }
    body = client.post("/workflows/validate", json=payload).json()
    assert body["is_valid"] is True


def test_absent_provider_passes_validation(client: TestClient):
    """provider is optional — omitting it uses the default (exa)."""
    payload = {
        "nodes": [
            {
                "id": "search_0",
                "type": "default",
                "data": {"nodeType": "webSearch", "query": "cats"},
            }
        ],
        "edges": [],
    }
    body = client.post("/workflows/validate", json=payload).json()
    assert body["is_valid"] is True


# ---------------------------------------------------------------------------
# Missing credentials — clear errors at call time, not startup
# ---------------------------------------------------------------------------


@pytest.mark.asyncio
async def test_exa_provider_missing_api_key_raises_runtime_error():
    from app.integrations.search.exa import ExaSearchProvider
    provider = ExaSearchProvider()
    with patch("app.integrations.search.exa.settings") as mock_settings:
        mock_settings.exa_api_key = None
        with pytest.raises(RuntimeError, match="EXA_API_KEY"):
            await provider.search(SearchRequest(query="test"))


@pytest.mark.asyncio
async def test_tavily_provider_missing_api_key_raises_runtime_error():
    from app.integrations.search.tavily import TavilySearchProvider
    provider = TavilySearchProvider()
    with patch("app.integrations.search.tavily.settings") as mock_settings:
        mock_settings.tavily_api_key = None
        with pytest.raises(RuntimeError, match="TAVILY_API_KEY"):
            await provider.search(SearchRequest(query="test"))


@pytest.mark.asyncio
async def test_brave_provider_missing_api_key_raises_runtime_error():
    from app.integrations.search.brave import BraveSearchProvider
    provider = BraveSearchProvider()
    with patch("app.integrations.search.brave.settings") as mock_settings:
        mock_settings.brave_api_key = None
        with pytest.raises(RuntimeError, match="BRAVE_API_KEY"):
            await provider.search(SearchRequest(query="test"))


# ---------------------------------------------------------------------------
# Executor — unit tests with mocked provider
# ---------------------------------------------------------------------------


@pytest.mark.asyncio
async def test_websearch_executor_returns_all_three_outputs():
    """Executor returns results (text), result_snippets (list), result_urls (list)."""
    from app.domain.nodes.executors.websearch import WebSearchExecutor
    from app.domain.execution.context import NodeExecutionContext

    mock_response = SearchResponse(
        results=[
            SearchResult(title="Cat facts", url="https://example.com/cats", snippet="Cats are great."),
            SearchResult(title="More cats", url="https://example.com/more", snippet="Even more cats."),
        ],
        provider="exa",
    )
    mock_provider = MagicMock()
    mock_provider.search = AsyncMock(return_value=mock_response)

    with patch(
        "app.domain.nodes.executors.websearch.get_search_provider",
        return_value=mock_provider,
    ):
        ctx = NodeExecutionContext(
            run_id="r",
            node_id="search_0",
            node_type="webSearch",
            config={},
            resolved_inputs={"query": "cats", "provider": "exa", "maxResults": "3"},
        )
        result = await WebSearchExecutor().execute(ctx)

    # Formatted text result
    assert "results" in result
    assert "Cat facts" in result["results"]

    # List outputs
    assert result["result_snippets"] == ["Cats are great.", "Even more cats."]
    assert result["result_urls"] == ["https://example.com/cats", "https://example.com/more"]

    mock_provider.search.assert_called_once()
    req: SearchRequest = mock_provider.search.call_args[0][0]
    assert req.query == "cats"
    assert req.max_results == 3


@pytest.mark.asyncio
async def test_websearch_executor_passes_exa_specific_params():
    """Exa search_type and category are forwarded in the SearchRequest."""
    from app.domain.nodes.executors.websearch import WebSearchExecutor
    from app.domain.execution.context import NodeExecutionContext

    mock_response = SearchResponse(results=[], provider="exa")
    mock_provider = MagicMock()
    mock_provider.search = AsyncMock(return_value=mock_response)

    with patch(
        "app.domain.nodes.executors.websearch.get_search_provider",
        return_value=mock_provider,
    ):
        ctx = NodeExecutionContext(
            run_id="r", node_id="search_0", node_type="webSearch", config={},
            resolved_inputs={
                "query": "AI papers",
                "provider": "exa",
                "searchType": "deep",
                "category": "research paper",
            },
        )
        await WebSearchExecutor().execute(ctx)

    req: SearchRequest = mock_provider.search.call_args[0][0]
    assert req.search_type == "deep"
    assert req.category == "research paper"


@pytest.mark.asyncio
async def test_websearch_executor_passes_tavily_specific_params():
    from app.domain.nodes.executors.websearch import WebSearchExecutor
    from app.domain.execution.context import NodeExecutionContext

    mock_response = SearchResponse(results=[], provider="tavily")
    mock_provider = MagicMock()
    mock_provider.search = AsyncMock(return_value=mock_response)

    with patch(
        "app.domain.nodes.executors.websearch.get_search_provider",
        return_value=mock_provider,
    ):
        ctx = NodeExecutionContext(
            run_id="r", node_id="search_0", node_type="webSearch", config={},
            resolved_inputs={
                "query": "stock news",
                "provider": "tavily",
                "searchDepth": "advanced",
                "topic": "finance",
            },
        )
        await WebSearchExecutor().execute(ctx)

    req: SearchRequest = mock_provider.search.call_args[0][0]
    assert req.search_depth == "advanced"
    assert req.topic == "finance"


@pytest.mark.asyncio
async def test_websearch_executor_passes_brave_specific_params():
    from app.domain.nodes.executors.websearch import WebSearchExecutor
    from app.domain.execution.context import NodeExecutionContext

    mock_response = SearchResponse(results=[], provider="brave")
    mock_provider = MagicMock()
    mock_provider.search = AsyncMock(return_value=mock_response)

    with patch(
        "app.domain.nodes.executors.websearch.get_search_provider",
        return_value=mock_provider,
    ):
        ctx = NodeExecutionContext(
            run_id="r", node_id="search_0", node_type="webSearch", config={},
            resolved_inputs={
                "query": "breaking news",
                "provider": "brave",
                "freshness": "pd",
                "country": "US",
            },
        )
        await WebSearchExecutor().execute(ctx)

    req: SearchRequest = mock_provider.search.call_args[0][0]
    assert req.freshness == "pd"
    assert req.country == "US"


@pytest.mark.asyncio
async def test_websearch_executor_rejects_empty_query():
    from app.domain.nodes.executors.websearch import WebSearchExecutor
    from app.domain.execution.context import NodeExecutionContext

    ctx = NodeExecutionContext(
        run_id="r", node_id="search_0", node_type="webSearch", config={},
        resolved_inputs={"query": ""},
    )
    with pytest.raises(ValueError, match="query"):
        await WebSearchExecutor().execute(ctx)


@pytest.mark.asyncio
async def test_websearch_executor_rejects_unsupported_provider():
    from app.domain.nodes.executors.websearch import WebSearchExecutor
    from app.domain.execution.context import NodeExecutionContext

    ctx = NodeExecutionContext(
        run_id="r", node_id="search_0", node_type="webSearch", config={},
        resolved_inputs={"query": "cats", "provider": "bing"},
    )
    with pytest.raises(ValueError, match="bing"):
        await WebSearchExecutor().execute(ctx)


@pytest.mark.asyncio
async def test_websearch_executor_defaults_to_exa_when_no_provider():
    """Omitting provider should use exa (the DEFAULT_PROVIDER)."""
    from app.domain.nodes.executors.websearch import WebSearchExecutor
    from app.domain.execution.context import NodeExecutionContext

    mock_response = SearchResponse(results=[], provider="exa")
    mock_provider = MagicMock()
    mock_provider.search = AsyncMock(return_value=mock_response)

    captured_name = {}

    def fake_get_provider(name):
        captured_name["name"] = name
        return mock_provider

    with patch(
        "app.domain.nodes.executors.websearch.get_search_provider",
        side_effect=fake_get_provider,
    ):
        ctx = NodeExecutionContext(
            run_id="r", node_id="search_0", node_type="webSearch", config={},
            resolved_inputs={"query": "cats"},
        )
        await WebSearchExecutor().execute(ctx)

    assert captured_name["name"] == "exa"


@pytest.mark.asyncio
async def test_websearch_executor_caps_max_results_at_20():
    """maxResults > 20 must be silently clamped to 20."""
    from app.domain.nodes.executors.websearch import WebSearchExecutor
    from app.domain.execution.context import NodeExecutionContext

    mock_response = SearchResponse(results=[], provider="exa")
    mock_provider = MagicMock()
    mock_provider.search = AsyncMock(return_value=mock_response)

    with patch(
        "app.domain.nodes.executors.websearch.get_search_provider",
        return_value=mock_provider,
    ):
        ctx = NodeExecutionContext(
            run_id="r", node_id="search_0", node_type="webSearch", config={},
            resolved_inputs={"query": "cats", "maxResults": "100"},
        )
        await WebSearchExecutor().execute(ctx)

    req: SearchRequest = mock_provider.search.call_args[0][0]
    assert req.max_results == 20


# ---------------------------------------------------------------------------
# Full mocked pipeline: input → webSearch → output
# ---------------------------------------------------------------------------


def test_full_mocked_pipeline_input_websearch_output(client: TestClient):
    mock_response = SearchResponse(
        results=[
            SearchResult(
                title="Test result",
                url="https://example.com",
                snippet="A test snippet.",
            )
        ],
        provider="exa",
    )
    mock_provider = MagicMock()
    mock_provider.search = AsyncMock(return_value=mock_response)

    with patch(
        "app.domain.nodes.executors.websearch.get_search_provider",
        return_value=mock_provider,
    ):
        payload = {
            "nodes": [
                {
                    "id": "input_0",
                    "type": "default",
                    "data": {
                        "nodeType": "input",
                        "inputType": "Text Field",
                        "text": "python tutorials",
                    },
                },
                {
                    "id": "search_0",
                    "type": "default",
                    "data": {
                        "nodeType": "webSearch",
                        "query": "{{ input_0.text }}",
                        "provider": "exa",
                        "maxResults": 3,
                    },
                },
                {
                    "id": "output_0",
                    "type": "default",
                    "data": {
                        "nodeType": "output",
                        "outputValue": "{{ search_0.results }}",
                        "outputType": "Text",
                    },
                },
            ],
            "edges": [
                {"source": "input_0", "target": "search_0"},
                {"source": "search_0", "target": "output_0"},
            ],
        }
        body = client.post("/workflows/run", json=payload).json()

    assert body["is_success"] is True, body.get("error")
    value = body["final_outputs"]["output_0"]["value"]
    assert "Test result" in value

    req: SearchRequest = mock_provider.search.call_args[0][0]
    assert req.query == "python tutorials"
