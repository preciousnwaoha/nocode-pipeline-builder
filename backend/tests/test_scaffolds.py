"""
Tests for scaffold node executors: fileLoader, urlScraper, codeExecution, workflow.

Scaffold nodes have their schemas fully defined and validation working.
Their executors either raise NotImplementedError (not yet built) or RuntimeError
(disabled for safety). Tests confirm:
  - Schema validation catches bad input
  - Executors produce informative errors rather than crashing silently
"""
import pytest
from unittest.mock import AsyncMock, MagicMock, patch
from fastapi.testclient import TestClient


# ---------------------------------------------------------------------------
# File Loader
# ---------------------------------------------------------------------------


def test_file_loader_invalid_source_mode_rejected(client: TestClient):
    payload = {
        "nodes": [
            {
                "id": "fl_0",
                "type": "default",
                "data": {
                    "nodeType": "fileLoader",
                    "sourceMode": "dropbox",  # not in enum
                },
            }
        ],
        "edges": [],
    }
    body = client.post("/workflows/validate", json=payload).json()
    assert body["is_valid"] is False
    codes = [e["code"] for e in body["errors"]]
    assert "invalid_enum_value" in codes


def test_file_loader_missing_source_mode_rejected(client: TestClient):
    payload = {
        "nodes": [
            {
                "id": "fl_0",
                "type": "default",
                "data": {"nodeType": "fileLoader"},
            }
        ],
        "edges": [],
    }
    body = client.post("/workflows/validate", json=payload).json()
    assert body["is_valid"] is False
    codes = [e["code"] for e in body["errors"]]
    assert "missing_required_field" in codes


def test_file_loader_executor_raises_not_implemented(client: TestClient):
    """Execution of fileLoader always returns a not-implemented error."""
    payload = {
        "nodes": [
            {
                "id": "fl_0",
                "type": "default",
                "data": {"nodeType": "fileLoader", "sourceMode": "upload"},
            },
            {
                "id": "output_0",
                "type": "default",
                "data": {
                    "nodeType": "output",
                    "outputValue": "{{ fl_0.processed_text }}",
                    "outputType": "Text",
                },
            },
        ],
        "edges": [{"source": "fl_0", "target": "output_0"}],
    }
    body = client.post("/workflows/run", json=payload).json()
    assert body["is_success"] is False
    assert body["error"] is not None


# ---------------------------------------------------------------------------
# URL Scraper
# ---------------------------------------------------------------------------


def test_url_scraper_invalid_url_rejected(client: TestClient):
    payload = {
        "nodes": [
            {
                "id": "scrape_0",
                "type": "default",
                "data": {
                    "nodeType": "urlScraper",
                    "url": "not-a-url",  # missing scheme
                },
            }
        ],
        "edges": [],
    }
    body = client.post("/workflows/validate", json=payload).json()
    assert body["is_valid"] is False
    codes = [e["code"] for e in body["errors"]]
    assert "invalid_url" in codes


def test_url_scraper_max_pages_out_of_range_rejected(client: TestClient):
    payload = {
        "nodes": [
            {
                "id": "scrape_0",
                "type": "default",
                "data": {
                    "nodeType": "urlScraper",
                    "url": "https://example.com",
                    "maxPages": 99,  # > 20
                },
            }
        ],
        "edges": [],
    }
    body = client.post("/workflows/validate", json=payload).json()
    assert body["is_valid"] is False
    codes = [e["code"] for e in body["errors"]]
    assert "field_out_of_range" in codes


@pytest.mark.asyncio
async def test_url_scraper_executor_mocked_fetch():
    """Executor returns stripped text when HTTP succeeds."""
    from app.domain.nodes.executors.urlscraper import UrlScraperExecutor
    from app.domain.execution.context import NodeExecutionContext

    mock_resp = MagicMock()
    mock_resp.text = "<html><body><h1>Hello</h1><p>World</p></body></html>"
    mock_resp.raise_for_status = MagicMock()

    mock_client = AsyncMock()
    mock_client.__aenter__ = AsyncMock(return_value=mock_client)
    mock_client.__aexit__ = AsyncMock(return_value=False)
    mock_client.get = AsyncMock(return_value=mock_resp)

    with patch("app.domain.nodes.executors.urlscraper.httpx.AsyncClient", return_value=mock_client):
        ctx = NodeExecutionContext(
            run_id="r", node_id="scrape_0", node_type="urlScraper", config={},
            resolved_inputs={"url": "https://example.com"},
        )
        result = await UrlScraperExecutor().execute(ctx)

    assert "text" in result
    assert "Hello" in result["text"]
    assert "World" in result["text"]
    assert result["pages"] == "https://example.com"


@pytest.mark.asyncio
async def test_url_scraper_subpages_raises_not_implemented():
    from app.domain.nodes.executors.urlscraper import UrlScraperExecutor
    from app.domain.execution.context import NodeExecutionContext

    ctx = NodeExecutionContext(
        run_id="r", node_id="scrape_0", node_type="urlScraper", config={},
        resolved_inputs={"url": "https://example.com", "scrapeSubpages": "true"},
    )
    with pytest.raises(NotImplementedError, match="subpage"):
        await UrlScraperExecutor().execute(ctx)


# ---------------------------------------------------------------------------
# Code Execution (always disabled)
# ---------------------------------------------------------------------------


def test_code_execution_missing_code_rejected(client: TestClient):
    payload = {
        "nodes": [
            {
                "id": "code_0",
                "type": "default",
                "data": {"nodeType": "codeExecution", "language": "python"},
                # code is required but missing
            }
        ],
        "edges": [],
    }
    body = client.post("/workflows/validate", json=payload).json()
    assert body["is_valid"] is False
    codes = [e["code"] for e in body["errors"]]
    assert "missing_required_field" in codes


def test_code_execution_invalid_language_rejected(client: TestClient):
    payload = {
        "nodes": [
            {
                "id": "code_0",
                "type": "default",
                "data": {
                    "nodeType": "codeExecution",
                    "language": "cobol",  # not in enum
                    "code": "print('hi')",
                },
            }
        ],
        "edges": [],
    }
    body = client.post("/workflows/validate", json=payload).json()
    assert body["is_valid"] is False
    codes = [e["code"] for e in body["errors"]]
    assert "invalid_enum_value" in codes


def test_code_execution_always_fails_with_sandbox_error(client: TestClient):
    """Execution is intentionally disabled; must return a clear sandbox error."""
    payload = {
        "nodes": [
            {
                "id": "code_0",
                "type": "default",
                "data": {
                    "nodeType": "codeExecution",
                    "language": "python",
                    "code": "print('hello')",
                },
            },
            {
                "id": "output_0",
                "type": "default",
                "data": {
                    "nodeType": "output",
                    "outputValue": "{{ code_0.stdout }}",
                    "outputType": "Text",
                },
            },
        ],
        "edges": [{"source": "code_0", "target": "output_0"}],
    }
    body = client.post("/workflows/run", json=payload).json()
    assert body["is_success"] is False
    assert body["error"] is not None
    assert "sandbox" in body["error"].lower()


# ---------------------------------------------------------------------------
# Workflow node (requires persistence layer)
# ---------------------------------------------------------------------------


def test_workflow_node_missing_workflow_id_rejected(client: TestClient):
    payload = {
        "nodes": [
            {
                "id": "wf_0",
                "type": "default",
                "data": {"nodeType": "workflow"},  # workflowId missing
            }
        ],
        "edges": [],
    }
    body = client.post("/workflows/validate", json=payload).json()
    assert body["is_valid"] is False
    codes = [e["code"] for e in body["errors"]]
    assert "missing_required_field" in codes


def test_workflow_node_executor_fails_without_storage(client: TestClient):
    """Execution must fail clearly until persistence is implemented."""
    payload = {
        "nodes": [
            {
                "id": "wf_0",
                "type": "default",
                "data": {"nodeType": "workflow", "workflowId": "wf-123"},
            },
            {
                "id": "output_0",
                "type": "default",
                "data": {
                    "nodeType": "output",
                    "outputValue": "{{ wf_0.output }}",
                    "outputType": "Text",
                },
            },
        ],
        "edges": [{"source": "wf_0", "target": "output_0"}],
    }
    body = client.post("/workflows/run", json=payload).json()
    assert body["is_success"] is False
    assert body["error"] is not None


# ---------------------------------------------------------------------------
# Text node regression (Task 5)
# ---------------------------------------------------------------------------


def test_text_node_with_variable_reference(client: TestClient):
    """Text node must resolve {{ variable }} references and pass the result downstream."""
    payload = {
        "nodes": [
            {
                "id": "input_0",
                "type": "default",
                "data": {"nodeType": "input", "inputType": "Text Field", "text": "pipeline"},
            },
            {
                "id": "text_0",
                "type": "default",
                "data": {"nodeType": "text", "text": "Hello from {{ input_0.text }}!"},
            },
            {
                "id": "output_0",
                "type": "default",
                "data": {
                    "nodeType": "output",
                    "outputValue": "{{ text_0.text }}",
                    "outputType": "Text",
                },
            },
        ],
        "edges": [
            {"source": "input_0", "target": "text_0"},
            {"source": "text_0", "target": "output_0"},
        ],
    }
    body = client.post("/workflows/run", json=payload).json()
    assert body["is_success"] is True
    assert body["final_outputs"]["output_0"]["value"] == "Hello from pipeline!"


def test_text_node_multiple_variables(client: TestClient):
    """Text node can interpolate multiple variables in a single template."""
    payload = {
        "nodes": [
            {
                "id": "a",
                "type": "default",
                "data": {"nodeType": "text", "text": "foo"},
            },
            {
                "id": "b",
                "type": "default",
                "data": {"nodeType": "text", "text": "bar"},
            },
            {
                "id": "combined",
                "type": "default",
                "data": {"nodeType": "text", "text": "{{ a.text }}-{{ b.text }}"},
            },
            {
                "id": "output_0",
                "type": "default",
                "data": {
                    "nodeType": "output",
                    "outputValue": "{{ combined.text }}",
                    "outputType": "Text",
                },
            },
        ],
        "edges": [
            {"source": "a", "target": "combined"},
            {"source": "b", "target": "combined"},
            {"source": "combined", "target": "output_0"},
        ],
    }
    body = client.post("/workflows/run", json=payload).json()
    assert body["is_success"] is True
    assert body["final_outputs"]["output_0"]["value"] == "foo-bar"
