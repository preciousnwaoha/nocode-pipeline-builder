"""
Tests for POST /workflows/run (ExecutionEngine).

Only nodes with registered executors are tested here:
  input, text, output, time, wait

LLM, webSearch, api, youtubeTranscript require external services and will be
tested separately once provider adapters are implemented.

Run from backend/:
    pytest tests/ -v
"""

import pytest
from fastapi.testclient import TestClient


# ---------------------------------------------------------------------------
# Simple pipelines using only implemented executors
# ---------------------------------------------------------------------------


def test_run_input_to_output(client: TestClient):
    """Minimal pipeline: input (Text Field) → output. No variable references."""
    payload = {
        "nodes": [
            {
                "id": "input_0",
                "type": "default",
                "data": {"nodeType": "input", "inputType": "Text Field", "text": "Hello world"},
            },
            {
                "id": "output_0",
                "type": "default",
                "data": {
                    "nodeType": "output",
                    "outputValue": "{{ input_0.text }}",
                    "outputType": "Text",
                },
            },
        ],
        "edges": [{"source": "input_0", "target": "output_0"}],
    }
    response = client.post("/workflows/run", json=payload)
    assert response.status_code == 200

    body = response.json()
    assert body["is_success"] is True
    assert body["error"] is None

    # The output node's rendered value should be the input text
    output_result = body["final_outputs"]["output_0"]
    assert output_result["value"] == "Hello world"
    assert output_result["type"] == "Text"


def test_run_input_text_output_pipeline(client: TestClient):
    """input → text (with variable) → output."""
    payload = {
        "nodes": [
            {
                "id": "input_0",
                "type": "default",
                "data": {"nodeType": "input", "inputType": "Text Field", "text": "world"},
            },
            {
                "id": "text_0",
                "type": "default",
                "data": {"nodeType": "text", "text": "Hello, {{ input_0.text }}!"},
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
    response = client.post("/workflows/run", json=payload)
    body = response.json()

    assert body["is_success"] is True
    assert body["final_outputs"]["output_0"]["value"] == "Hello, world!"


def test_run_returns_run_id(client: TestClient):
    """Every run should return a unique run_id."""
    payload = {
        "nodes": [
            {"id": "input_0", "type": "default", "data": {"nodeType": "input", "inputType": "Text Field", "text": "hi"}},
            {"id": "output_0", "type": "default", "data": {"nodeType": "output", "outputValue": "{{ input_0.text }}", "outputType": "Text"}},
        ],
        "edges": [{"source": "input_0", "target": "output_0"}],
    }
    r1 = client.post("/workflows/run", json=payload).json()
    r2 = client.post("/workflows/run", json=payload).json()

    assert r1["run_id"] != r2["run_id"]


def test_run_includes_all_node_results(client: TestClient):
    """node_results should contain one entry per node in execution order."""
    payload = {
        "nodes": [
            {"id": "input_0", "type": "default", "data": {"nodeType": "input", "inputType": "Text Field", "text": "hi"}},
            {"id": "text_0", "type": "default", "data": {"nodeType": "text", "text": "{{ input_0.text }}"}},
            {"id": "output_0", "type": "default", "data": {"nodeType": "output", "outputValue": "{{ text_0.text }}", "outputType": "Text"}},
        ],
        "edges": [
            {"source": "input_0", "target": "text_0"},
            {"source": "text_0", "target": "output_0"},
        ],
    }
    body = client.post("/workflows/run", json=payload).json()

    node_ids = [r["node_id"] for r in body["node_results"]]
    assert set(node_ids) == {"input_0", "text_0", "output_0"}


def test_run_time_node(client: TestClient):
    """Time node should execute and return a non-empty 'now' value."""
    payload = {
        "nodes": [
            {
                "id": "time_0",
                "type": "default",
                "data": {"nodeType": "time", "timezone": "UTC", "format": "YYYY-MM-DD"},
            },
            {
                "id": "output_0",
                "type": "default",
                "data": {
                    "nodeType": "output",
                    "outputValue": "{{ time_0.now }}",
                    "outputType": "Text",
                },
            },
        ],
        "edges": [{"source": "time_0", "target": "output_0"}],
    }
    body = client.post("/workflows/run", json=payload).json()

    assert body["is_success"] is True
    now_value = body["final_outputs"]["output_0"]["value"]
    # Should look like YYYY-MM-DD
    assert len(now_value) == 10
    assert now_value[4] == "-" and now_value[7] == "-"


def test_run_wait_node(client: TestClient):
    """Wait node with a 0-duration should complete immediately and return 'done'."""
    payload = {
        "nodes": [
            {
                "id": "wait_0",
                "type": "default",
                "data": {"nodeType": "wait", "duration": 0, "unit": "seconds"},
            },
            {
                "id": "output_0",
                "type": "default",
                "data": {
                    "nodeType": "output",
                    "outputValue": "{{ wait_0.done }}",
                    "outputType": "Text",
                },
            },
        ],
        "edges": [{"source": "wait_0", "target": "output_0"}],
    }
    body = client.post("/workflows/run", json=payload).json()

    assert body["is_success"] is True
    assert body["final_outputs"]["output_0"]["value"] == "complete"


# ---------------------------------------------------------------------------
# Unregistered executor — clear error, not a crash
# ---------------------------------------------------------------------------


def test_run_unregistered_node_type_returns_clear_error(client: TestClient):
    """
    The full test-sample pipeline includes an llm node, which has no executor yet.
    The engine should fail with a descriptive error rather than raising an exception.
    """
    payload = {
        "nodes": [
            {
                "id": "input_0",
                "type": "default",
                "data": {"nodeType": "input", "inputType": "Text Field", "text": "Hello world"},
            },
            {
                "id": "llm_0",
                "type": "default",
                "data": {
                    "nodeType": "llm",
                    "system": "You are helpful",
                    "prompt": "Summarize this: {{ input_0.text }}",
                    "model": "gpt-4",
                },
            },
            {
                "id": "output_0",
                "type": "default",
                "data": {
                    "nodeType": "output",
                    "outputValue": "{{ llm_0.response }}",
                    "outputType": "Text",
                },
            },
        ],
        "edges": [
            {"source": "input_0", "target": "llm_0"},
            {"source": "llm_0", "target": "output_0"},
        ],
    }
    body = client.post("/workflows/run", json=payload).json()

    assert body["is_success"] is False
    assert body["error"] is not None
    assert "llm" in body["error"]


# ---------------------------------------------------------------------------
# Validation gate — invalid workflow should not reach the engine
# ---------------------------------------------------------------------------


def test_run_invalid_workflow_is_rejected_before_execution(client: TestClient):
    """A workflow that fails validation must not be executed."""
    payload = {
        "nodes": [
            # LLM node missing all required fields
            {"id": "llm_0", "type": "default", "data": {"nodeType": "llm"}},
        ],
        "edges": [],
    }
    body = client.post("/workflows/run", json=payload).json()

    assert body["is_success"] is False
    assert "Validation failed" in body["error"]
    # No node results — never entered execution
    assert body["node_results"] == []


# ---------------------------------------------------------------------------
# Variable propagation across multiple nodes
# ---------------------------------------------------------------------------


def test_variable_propagates_through_text_chain(client: TestClient):
    """input → text_a → text_b → output; value flows through the full chain."""
    payload = {
        "nodes": [
            {"id": "input_0", "type": "default", "data": {"nodeType": "input", "inputType": "Text Field", "text": "base"}},
            {"id": "text_a",  "type": "default", "data": {"nodeType": "text", "text": "{{ input_0.text }}-a"}},
            {"id": "text_b",  "type": "default", "data": {"nodeType": "text", "text": "{{ text_a.text }}-b"}},
            {"id": "output_0","type": "default", "data": {"nodeType": "output", "outputValue": "{{ text_b.text }}", "outputType": "Text"}},
        ],
        "edges": [
            {"source": "input_0", "target": "text_a"},
            {"source": "text_a",  "target": "text_b"},
            {"source": "text_b",  "target": "output_0"},
        ],
    }
    body = client.post("/workflows/run", json=payload).json()

    assert body["is_success"] is True
    assert body["final_outputs"]["output_0"]["value"] == "base-a-b"
