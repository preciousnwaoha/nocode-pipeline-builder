"""
Tests for POST /workflows/validate.

Run from backend/:
    pip install -r requirements.txt
    pytest tests/ -v
"""

import pytest
from fastapi.testclient import TestClient


# ---------------------------------------------------------------------------
# Fixtures / shared payloads
# ---------------------------------------------------------------------------

VALID_PIPELINE = {
    "nodes": [
        {
            "id": "input_0",
            "type": "default",
            "data": {
                "nodeType": "input",
                "inputType": "Text Field",
                "text": "Hello world",
            },
        },
        {
            "id": "llm_0",
            "type": "default",
            "data": {
                "nodeType": "llm",
                "system": "You are helpful",
                "prompt": "Summarize this: {{ input_0.text }}",
                "model": "gpt-4o",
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


# ---------------------------------------------------------------------------
# Happy path
# ---------------------------------------------------------------------------


def test_valid_pipeline_is_accepted(client: TestClient):
    """A clean input → llm → output pipeline should pass validation."""
    response = client.post("/workflows/validate", json=VALID_PIPELINE)
    assert response.status_code == 200

    body = response.json()
    assert body["is_valid"] is True
    assert body["errors"] == []


def test_valid_pipeline_returns_correct_topological_order(client: TestClient):
    """Nodes should be ordered input_0 → llm_0 → output_0."""
    response = client.post("/workflows/validate", json=VALID_PIPELINE)
    body = response.json()

    assert body["is_valid"] is True
    order = body["topological_order"]
    assert order == ["input_0", "llm_0", "output_0"]


# ---------------------------------------------------------------------------
# Node type validation
# ---------------------------------------------------------------------------


def test_unknown_node_type_raises_error(client: TestClient):
    payload = {
        "nodes": [
            {"id": "x_0", "type": "default", "data": {"nodeType": "doesNotExist"}}
        ],
        "edges": [],
    }
    response = client.post("/workflows/validate", json=payload)
    body = response.json()

    assert response.status_code == 200
    assert body["is_valid"] is False
    codes = [e["code"] for e in body["errors"]]
    assert "unknown_node_type" in codes


def test_missing_required_field_raises_error(client: TestClient):
    """LLM node missing 'model' should fail required-field check."""
    payload = {
        "nodes": [
            {
                "id": "llm_0",
                "type": "default",
                "data": {
                    "nodeType": "llm",
                    "system": "You are helpful",
                    "prompt": "Say hi",
                    # 'model' intentionally omitted
                },
            }
        ],
        "edges": [],
    }
    response = client.post("/workflows/validate", json=payload)
    body = response.json()

    assert response.status_code == 200
    assert body["is_valid"] is False
    codes = [e["code"] for e in body["errors"]]
    assert "missing_required_field" in codes


# ---------------------------------------------------------------------------
# Variable resolution
# ---------------------------------------------------------------------------


def test_variable_referencing_nonexistent_node_raises_error(client: TestClient):
    """{{ ghost_node.text }} should fail because ghost_node does not exist."""
    payload = {
        "nodes": [
            {
                "id": "llm_0",
                "type": "default",
                "data": {
                    "nodeType": "llm",
                    "system": "You are helpful",
                    "prompt": "Summarize: {{ ghost_node.text }}",
                    "model": "gpt-4o",
                },
            }
        ],
        "edges": [],
    }
    response = client.post("/workflows/validate", json=payload)
    body = response.json()

    assert body["is_valid"] is False
    codes = [e["code"] for e in body["errors"]]
    assert "unknown_variable_source" in codes


def test_variable_referencing_nonexistent_output_field_raises_error(client: TestClient):
    """{{ input_0.nonexistentField }} should fail because that output field is not defined."""
    payload = {
        "nodes": [
            {
                "id": "input_0",
                "type": "default",
                "data": {"nodeType": "input", "inputType": "Text Field"},
            },
            {
                "id": "llm_0",
                "type": "default",
                "data": {
                    "nodeType": "llm",
                    "system": "You are helpful",
                    "prompt": "Use: {{ input_0.nonexistentField }}",
                    "model": "gpt-4o",
                },
            },
        ],
        "edges": [{"source": "input_0", "target": "llm_0"}],
    }
    response = client.post("/workflows/validate", json=payload)
    body = response.json()

    assert body["is_valid"] is False
    codes = [e["code"] for e in body["errors"]]
    assert "unknown_variable_field" in codes


# ---------------------------------------------------------------------------
# Edge validation
# ---------------------------------------------------------------------------


def test_edge_to_nonexistent_node_raises_error(client: TestClient):
    payload = {
        "nodes": [
            {
                "id": "input_0",
                "type": "default",
                "data": {"nodeType": "input", "inputType": "Text Field"},
            }
        ],
        "edges": [{"source": "input_0", "target": "ghost_0"}],
    }
    response = client.post("/workflows/validate", json=payload)
    body = response.json()

    assert body["is_valid"] is False
    codes = [e["code"] for e in body["errors"]]
    assert "unknown_edge_target" in codes


# ---------------------------------------------------------------------------
# DAG / cycle detection
# ---------------------------------------------------------------------------


def test_cycle_is_detected(client: TestClient):
    """A → B → A is a cycle and must be rejected."""
    payload = {
        "nodes": [
            {
                "id": "a",
                "type": "default",
                "data": {"nodeType": "text", "text": "hello"},
            },
            {
                "id": "b",
                "type": "default",
                "data": {"nodeType": "text", "text": "world"},
            },
        ],
        "edges": [
            {"source": "a", "target": "b"},
            {"source": "b", "target": "a"},
        ],
    }
    response = client.post("/workflows/validate", json=payload)
    body = response.json()

    assert body["is_valid"] is False
    codes = [e["code"] for e in body["errors"]]
    assert "cycle_detected" in codes


# ---------------------------------------------------------------------------
# Empty graph
# ---------------------------------------------------------------------------


def test_empty_workflow_is_valid(client: TestClient):
    """An empty workflow (no nodes, no edges) has nothing to reject."""
    response = client.post("/workflows/validate", json={"nodes": [], "edges": []})
    body = response.json()

    assert response.status_code == 200
    assert body["is_valid"] is True
    assert body["topological_order"] == []


# ---------------------------------------------------------------------------
# Conditional outputs — input node
# The input node only exposes certain fields based on inputType.
# Referencing an unavailable conditional field must be rejected.
# ---------------------------------------------------------------------------


def test_input_text_field_mode_exposes_text_not_file_fields(client: TestClient):
    """When inputType='Text Field', only 'text' is valid; file fields are not."""
    payload = {
        "nodes": [
            {
                "id": "input_0",
                "type": "default",
                "data": {"nodeType": "input", "inputType": "Text Field"},
            },
            {
                "id": "output_0",
                "type": "default",
                "data": {
                    "nodeType": "output",
                    "outputValue": "{{ input_0.file }}",   # 'file' only exists in File mode
                    "outputType": "Text",
                },
            },
        ],
        "edges": [{"source": "input_0", "target": "output_0"}],
    }
    response = client.post("/workflows/validate", json=payload)
    body = response.json()

    assert body["is_valid"] is False
    codes = [e["code"] for e in body["errors"]]
    assert "unknown_variable_field" in codes


def test_input_file_mode_exposes_file_fields_not_text(client: TestClient):
    """When inputType='File', file/parsed_text/file_name are valid but 'text' is not."""
    # File fields should be accepted
    for valid_field in ("file", "parsed_text", "file_name"):
        payload = {
            "nodes": [
                {
                    "id": "input_0",
                    "type": "default",
                    "data": {"nodeType": "input", "inputType": "File"},
                },
                {
                    "id": "output_0",
                    "type": "default",
                    "data": {
                        "nodeType": "output",
                        "outputValue": f"{{{{ input_0.{valid_field} }}}}",
                        "outputType": "Text",
                    },
                },
            ],
            "edges": [{"source": "input_0", "target": "output_0"}],
        }
        resp = client.post("/workflows/validate", json=payload)
        assert resp.json()["is_valid"] is True, f"'{valid_field}' should be valid in File mode"

    # 'text' is only valid in Text Field mode
    payload = {
        "nodes": [
            {
                "id": "input_0",
                "type": "default",
                "data": {"nodeType": "input", "inputType": "File"},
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
    resp = client.post("/workflows/validate", json=payload)
    assert resp.json()["is_valid"] is False, "'text' must be invalid in File mode"


def test_error_message_lists_available_fields(client: TestClient):
    """The error message for an unavailable conditional field should name what IS available."""
    payload = {
        "nodes": [
            {
                "id": "input_0",
                "type": "default",
                "data": {"nodeType": "input", "inputType": "Text Field"},
            },
            {
                "id": "output_0",
                "type": "default",
                "data": {
                    "nodeType": "output",
                    "outputValue": "{{ input_0.file }}",
                    "outputType": "Text",
                },
            },
        ],
        "edges": [{"source": "input_0", "target": "output_0"}],
    }
    response = client.post("/workflows/validate", json=payload)
    error_messages = [e["message"] for e in response.json()["errors"]]
    # The error should tell the user what fields ARE available
    assert any("text" in msg for msg in error_messages), (
        "Error message should name the available field ('text') to help the user fix it"
    )


# ---------------------------------------------------------------------------
# Output field names — must match frontend outputFields.label exactly
# A mismatch here means variables like {{ node.field }} will fail validation.
# ---------------------------------------------------------------------------


@pytest.mark.parametrize("node_type,output_field", [
    # These were previously mismatched between frontend config and backend spec.
    # The canonical names live in specs.py; frontend configs must match.
    ("webSearch", "results"),        # NOT "snippets"
    ("api",       "response"),       # NOT "output"
    ("time",      "now"),            # NOT "processed_time"
    ("wait",      "done"),           # NOT "status"
    # Nodes that were already correct — kept here as regression anchors.
    ("input",          "text"),
    ("llm",            "response"),
    ("youtubeTranscript", "transcript"),
])
def test_output_field_name_matches_spec(client: TestClient, node_type: str, output_field: str):
    """
    Validate that a downstream node can reference each node's canonical output field.
    If a field name in specs.py ever drifts from the frontend config label, this test
    will catch it as an 'unknown_variable_field' error.
    """
    source_data: dict = {"nodeType": node_type}

    # Satisfy the minimum required fields per node type so validation reaches
    # the variable-resolution stage rather than failing on missing required fields.
    required_defaults = {
        "input":            {"inputType": "Text Field"},
        "text":             {"text": "hello"},
        "llm":              {"system": "sys", "prompt": "p", "model": "gpt-4o"},
        "output":           {"outputValue": "", "outputType": "Text"},
        "webSearch":        {"query": "test"},
        "api":              {"url": "http://example.com", "method": "GET"},
        "time":             {},
        "wait":             {"duration": 1},
        "youtubeTranscript": {"url": "http://youtube.com/watch?v=abc"},
    }
    source_data.update(required_defaults.get(node_type, {}))

    payload = {
        "nodes": [
            {"id": "source_0", "type": "default", "data": source_data},
            {
                "id": "consumer_0",
                "type": "default",
                "data": {
                    "nodeType": "output",
                    "outputValue": f"{{{{ source_0.{output_field} }}}}",
                    "outputType": "Text",
                },
            },
        ],
        "edges": [{"source": "source_0", "target": "consumer_0"}],
    }

    response = client.post("/workflows/validate", json=payload)
    body = response.json()

    assert response.status_code == 200
    assert body["is_valid"] is True, (
        f"Expected {{ source_0.{output_field} }} to be valid for node type '{node_type}', "
        f"but got errors: {body['errors']}"
    )


# ---------------------------------------------------------------------------
# Field schema validation — enum, numeric range, URL
# ---------------------------------------------------------------------------


def test_invalid_model_enum_value_raises_error(client: TestClient):
    """An unrecognised model name must be rejected with invalid_enum_value."""
    payload = {
        "nodes": [
            {
                "id": "llm_0",
                "type": "default",
                "data": {
                    "nodeType": "llm",
                    "system": "sys",
                    "prompt": "hi",
                    "model": "gpt-99-turbo-ultra",   # not in the allowed list
                },
            }
        ],
        "edges": [],
    }
    body = client.post("/workflows/validate", json=payload).json()
    assert body["is_valid"] is False
    codes = [e["code"] for e in body["errors"]]
    assert "invalid_enum_value" in codes


def test_invalid_input_type_enum_raises_error(client: TestClient):
    payload = {
        "nodes": [
            {
                "id": "input_0",
                "type": "default",
                "data": {"nodeType": "input", "inputType": "Audio"},  # not a valid type
            }
        ],
        "edges": [],
    }
    body = client.post("/workflows/validate", json=payload).json()
    assert body["is_valid"] is False
    codes = [e["code"] for e in body["errors"]]
    assert "invalid_enum_value" in codes


def test_invalid_output_type_enum_raises_error(client: TestClient):
    payload = {
        "nodes": [
            {
                "id": "output_0",
                "type": "default",
                "data": {
                    "nodeType": "output",
                    "outputValue": "hello",
                    "outputType": "Video",   # not in ["Text", "Image"]
                },
            }
        ],
        "edges": [],
    }
    body = client.post("/workflows/validate", json=payload).json()
    assert body["is_valid"] is False
    codes = [e["code"] for e in body["errors"]]
    assert "invalid_enum_value" in codes


def test_invalid_api_method_enum_raises_error(client: TestClient):
    payload = {
        "nodes": [
            {
                "id": "api_0",
                "type": "default",
                "data": {
                    "nodeType": "api",
                    "url": "https://example.com",
                    "method": "FETCH",   # not a valid HTTP method
                },
            }
        ],
        "edges": [],
    }
    body = client.post("/workflows/validate", json=payload).json()
    assert body["is_valid"] is False
    codes = [e["code"] for e in body["errors"]]
    assert "invalid_enum_value" in codes


def test_negative_wait_duration_raises_error(client: TestClient):
    payload = {
        "nodes": [
            {
                "id": "wait_0",
                "type": "default",
                "data": {"nodeType": "wait", "duration": -5},
            }
        ],
        "edges": [],
    }
    body = client.post("/workflows/validate", json=payload).json()
    assert body["is_valid"] is False
    codes = [e["code"] for e in body["errors"]]
    assert "field_out_of_range" in codes


def test_excessive_wait_duration_raises_error(client: TestClient):
    """Durations beyond 3600 s (1 hour) are rejected to prevent runaway pipelines."""
    payload = {
        "nodes": [
            {
                "id": "wait_0",
                "type": "default",
                "data": {"nodeType": "wait", "duration": 9999},
            }
        ],
        "edges": [],
    }
    body = client.post("/workflows/validate", json=payload).json()
    assert body["is_valid"] is False
    codes = [e["code"] for e in body["errors"]]
    assert "field_out_of_range" in codes


def test_non_numeric_wait_duration_raises_error(client: TestClient):
    payload = {
        "nodes": [
            {
                "id": "wait_0",
                "type": "default",
                "data": {"nodeType": "wait", "duration": "fast"},
            }
        ],
        "edges": [],
    }
    body = client.post("/workflows/validate", json=payload).json()
    assert body["is_valid"] is False
    codes = [e["code"] for e in body["errors"]]
    assert "invalid_field_type" in codes


def test_invalid_wait_unit_raises_error(client: TestClient):
    payload = {
        "nodes": [
            {
                "id": "wait_0",
                "type": "default",
                "data": {"nodeType": "wait", "duration": 5, "unit": "milliseconds"},
            }
        ],
        "edges": [],
    }
    body = client.post("/workflows/validate", json=payload).json()
    assert body["is_valid"] is False
    codes = [e["code"] for e in body["errors"]]
    assert "invalid_enum_value" in codes


def test_invalid_llm_temperature_range_raises_error(client: TestClient):
    """Temperature must be 0.0 – 2.0; values outside that range are rejected."""
    payload = {
        "nodes": [
            {
                "id": "llm_0",
                "type": "default",
                "data": {
                    "nodeType": "llm",
                    "prompt": "hi",
                    "model": "gpt-4o",
                    "temperature": 5.0,  # exceeds max of 2.0
                },
            }
        ],
        "edges": [],
    }
    body = client.post("/workflows/validate", json=payload).json()
    assert body["is_valid"] is False
    codes = [e["code"] for e in body["errors"]]
    assert "field_out_of_range" in codes


@pytest.mark.parametrize("node_type,bad_url,field_name", [
    ("api",              "not-a-url",                "url"),
    ("api",              "ftp://example.com",         "url"),
    ("youtubeTranscript", "youtube.com/watch?v=abc",  "url"),
])
def test_bad_url_raises_error(client: TestClient, node_type: str, bad_url: str, field_name: str):
    """URL fields must start with http:// or https://."""
    base_data: dict = {"nodeType": node_type, field_name: bad_url}
    if node_type == "api":
        base_data["method"] = "GET"

    payload = {
        "nodes": [{"id": "node_0", "type": "default", "data": base_data}],
        "edges": [],
    }
    body = client.post("/workflows/validate", json=payload).json()
    assert body["is_valid"] is False
    codes = [e["code"] for e in body["errors"]]
    assert "invalid_url" in codes, f"Expected invalid_url for {node_type} with url={bad_url!r}, got {codes}"


def test_zero_duration_wait_is_valid(client: TestClient):
    """Zero duration is explicitly allowed (used in tests for instant completion)."""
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
                "data": {"nodeType": "output", "outputValue": "{{ wait_0.done }}", "outputType": "Text"},
            },
        ],
        "edges": [{"source": "wait_0", "target": "output_0"}],
    }
    body = client.post("/workflows/validate", json=payload).json()
    assert body["is_valid"] is True, f"Zero-duration wait should be valid, got: {body['errors']}"


def test_optional_llm_temperature_absent_is_valid(client: TestClient):
    """temperature is optional — a valid LLM node without it should still pass."""
    payload = {
        "nodes": [
            {
                "id": "llm_0",
                "type": "default",
                "data": {"nodeType": "llm", "prompt": "hi", "model": "gpt-4o"},
            }
        ],
        "edges": [],
    }
    body = client.post("/workflows/validate", json=payload).json()
    # The only error should be about missing required fields, NOT temperature
    codes = [e["code"] for e in body["errors"]]
    assert "field_out_of_range" not in codes
    assert "invalid_field_type" not in codes


# ---------------------------------------------------------------------------
# Health check (sanity)
# ---------------------------------------------------------------------------


def test_health_endpoint(client: TestClient):
    response = client.get("/health")
    assert response.status_code == 200
    assert response.json() == {"status": "ok"}


# ---------------------------------------------------------------------------
# Self-edge validation
# ---------------------------------------------------------------------------


def test_explicit_self_edge_is_rejected(client: TestClient):
    """An edge whose source and target are the same node must be rejected."""
    payload = {
        "nodes": [
            {"id": "text_0", "type": "default", "data": {"nodeType": "text", "text": "hello"}},
        ],
        "edges": [{"source": "text_0", "target": "text_0"}],
    }
    response = client.post("/workflows/validate", json=payload)
    body = response.json()

    assert body["is_valid"] is False
    codes = [e["code"] for e in body["errors"]]
    assert "self_edge" in codes


def test_self_edge_error_names_the_node(client: TestClient):
    """The self_edge error message should mention the offending node id."""
    payload = {
        "nodes": [
            {"id": "llm_0", "type": "default", "data": {
                "nodeType": "llm",
                "prompt": "hello",
                "model": "gpt-4o",
            }},
        ],
        "edges": [{"source": "llm_0", "target": "llm_0"}],
    }
    body = client.post("/workflows/validate", json=payload).json()

    assert body["is_valid"] is False
    self_edge_errors = [e for e in body["errors"] if e["code"] == "self_edge"]
    assert len(self_edge_errors) == 1
    assert "llm_0" in self_edge_errors[0]["message"]


def test_self_edge_does_not_also_raise_unknown_edge_errors(client: TestClient):
    """A self-edge should only produce self_edge, not unknown_edge_source/target."""
    payload = {
        "nodes": [
            {"id": "text_0", "type": "default", "data": {"nodeType": "text", "text": "hi"}},
        ],
        "edges": [{"source": "text_0", "target": "text_0"}],
    }
    body = client.post("/workflows/validate", json=payload).json()

    codes = [e["code"] for e in body["errors"]]
    assert "self_edge" in codes
    assert "unknown_edge_source" not in codes
    assert "unknown_edge_target" not in codes
