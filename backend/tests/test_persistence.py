"""
Tests for workflow CRUD and run history persistence.
"""
import pytest
from fastapi.testclient import TestClient


# ---------------------------------------------------------------------------
# Workflow CRUD
# ---------------------------------------------------------------------------

def test_list_workflows_empty_on_fresh_db(client: TestClient):
    # May not be empty if other tests ran first, but must return a list
    body = client.get("/workflows").json()
    assert isinstance(body, list)


def test_create_and_get_workflow(client: TestClient):
    payload = {
        "name": "My Test Workflow",
        "description": "A workflow created in tests",
        "definition": {
            "nodes": [
                {"id": "input_0", "type": "default", "data": {"nodeType": "input", "inputType": "Text Field"}},
            ],
            "edges": [],
        },
    }
    created = client.post("/workflows", json=payload).json()
    assert created["name"] == "My Test Workflow"
    assert created["description"] == "A workflow created in tests"
    assert "id" in created
    wf_id = created["id"]

    # Retrieve it
    fetched = client.get(f"/workflows/{wf_id}").json()
    assert fetched["id"] == wf_id
    assert fetched["name"] == "My Test Workflow"
    assert len(fetched["definition"]["nodes"]) == 1


def test_update_workflow_name(client: TestClient):
    payload = {
        "name": "Original Name",
        "definition": {"nodes": [], "edges": []},
    }
    wf_id = client.post("/workflows", json=payload).json()["id"]

    updated = client.put(f"/workflows/{wf_id}", json={"name": "Updated Name"}).json()
    assert updated["name"] == "Updated Name"

    # Fetch again to confirm persistence
    fetched = client.get(f"/workflows/{wf_id}").json()
    assert fetched["name"] == "Updated Name"


def test_delete_workflow(client: TestClient):
    payload = {"name": "To Delete", "definition": {"nodes": [], "edges": []}}
    wf_id = client.post("/workflows", json=payload).json()["id"]

    resp = client.delete(f"/workflows/{wf_id}")
    assert resp.status_code == 204

    resp2 = client.get(f"/workflows/{wf_id}")
    assert resp2.status_code == 404


def test_get_unknown_workflow_returns_404(client: TestClient):
    resp = client.get("/workflows/does-not-exist-xyz")
    assert resp.status_code == 404


def test_workflow_appears_in_list(client: TestClient):
    name = "List Check Workflow"
    wf_id = client.post("/workflows", json={
        "name": name,
        "definition": {"nodes": [], "edges": []},
    }).json()["id"]

    items = client.get("/workflows").json()
    ids = [w["id"] for w in items]
    assert wf_id in ids


# ---------------------------------------------------------------------------
# Run persistence
# ---------------------------------------------------------------------------

def test_run_is_persisted_and_retrievable(client: TestClient):
    payload = {
        "nodes": [
            {"id": "input_0", "type": "default", "data": {"nodeType": "input", "inputType": "Text Field", "text": "hello"}},
            {"id": "output_0", "type": "default", "data": {"nodeType": "output", "outputValue": "{{ input_0.text }}", "outputType": "Text"}},
        ],
        "edges": [{"source": "input_0", "target": "output_0"}],
    }
    run_body = client.post("/workflows/run", json=payload).json()
    assert run_body["is_success"] is True
    run_id = run_body["run_id"]

    # Retrieve the run
    run_record = client.get(f"/runs/{run_id}").json()
    assert run_record["id"] == run_id
    assert run_record["status"] == "success"
    assert "output_0" in run_record["final_outputs"]
    assert len(run_record["node_runs"]) == 2


def test_failed_run_is_persisted(client: TestClient):
    payload = {
        "nodes": [
            {"id": "input_0", "type": "default", "data": {"nodeType": "input", "inputType": "Text Field", "text": ""}},
            {"id": "api_0", "type": "default", "data": {"nodeType": "api", "method": "GET", "url": ""}},
        ],
        "edges": [{"source": "input_0", "target": "api_0"}],
    }
    run_body = client.post("/workflows/run", json=payload).json()
    run_id = run_body["run_id"]

    run_record = client.get(f"/runs/{run_id}").json()
    assert run_record["status"] == "error"
    assert run_record["error"] is not None


def test_run_list_endpoint(client: TestClient):
    runs = client.get("/runs").json()
    assert isinstance(runs, list)
    # Each entry has at least id and status
    for r in runs:
        assert "id" in r
        assert "status" in r


def test_run_list_is_ordered_most_recent_first(client: TestClient):
    payload = {
        "nodes": [
            {"id": "input_0", "type": "default", "data": {"nodeType": "input", "inputType": "Text Field", "text": "x"}},
            {"id": "output_0", "type": "default", "data": {"nodeType": "output", "outputValue": "{{ input_0.text }}", "outputType": "Text"}},
        ],
        "edges": [{"source": "input_0", "target": "output_0"}],
    }
    id1 = client.post("/workflows/run", json=payload).json()["run_id"]
    id2 = client.post("/workflows/run", json=payload).json()["run_id"]

    runs = client.get("/runs").json()
    ids = [r["id"] for r in runs]
    # Most recent run (id2) should appear before id1
    assert ids.index(id2) < ids.index(id1)


def test_get_unknown_run_returns_404(client: TestClient):
    resp = client.get("/runs/does-not-exist-run")
    assert resp.status_code == 404


# ---------------------------------------------------------------------------
# Workflow node (sub-workflow execution)
# ---------------------------------------------------------------------------

def test_workflow_node_runs_saved_workflow(client: TestClient):
    # 1. Save a simple workflow
    inner = {
        "name": "Inner Workflow",
        "definition": {
            "nodes": [
                {"id": "input_0", "type": "default", "data": {"nodeType": "input", "inputType": "Text Field", "text": "sub-result"}},
                {"id": "output_0", "type": "default", "data": {"nodeType": "output", "outputValue": "{{ input_0.text }}", "outputType": "Text"}},
            ],
            "edges": [{"source": "input_0", "target": "output_0"}],
        },
    }
    wf_id = client.post("/workflows", json=inner).json()["id"]

    # 2. Run an outer workflow that calls it
    outer = {
        "nodes": [
            {"id": "wf_0", "type": "default", "data": {"nodeType": "workflow", "workflowId": wf_id}},
            {"id": "out_0", "type": "default", "data": {"nodeType": "output", "outputValue": "{{ wf_0.output }}", "outputType": "Text"}},
        ],
        "edges": [{"source": "wf_0", "target": "out_0"}],
    }
    result = client.post("/workflows/run", json=outer).json()
    assert result["is_success"] is True, result.get("error")
    assert "sub-result" in result["final_outputs"]["out_0"]["value"]


def test_workflow_node_missing_id_fails(client: TestClient):
    payload = {
        "nodes": [
            {"id": "wf_0", "type": "default", "data": {"nodeType": "workflow", "workflowId": "nonexistent-id-xyz"}},
            {"id": "out_0", "type": "default", "data": {"nodeType": "output", "outputValue": "{{ wf_0.output }}", "outputType": "Text"}},
        ],
        "edges": [{"source": "wf_0", "target": "out_0"}],
    }
    result = client.post("/workflows/run", json=payload).json()
    assert result["is_success"] is False
    assert "nonexistent-id-xyz" in result["error"]
