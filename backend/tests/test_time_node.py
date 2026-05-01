"""
Tests for the upgraded Time node (mode="now" | "manual").

All tests use POST /workflows/run via the TestClient fixture.
"""
import re
import pytest
from fastapi.testclient import TestClient


def _time_payload(data: dict) -> dict:
    """Wrap a time node in a minimal pipeline that surfaces 'now' as an output."""
    return {
        "nodes": [
            {"id": "time_0", "type": "default", "data": {"nodeType": "time", **data}},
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


# ---------------------------------------------------------------------------
# mode="now" (default)
# ---------------------------------------------------------------------------


def test_time_now_mode_returns_iso_by_default(client: TestClient):
    """No fields set → ISO format, UTC timezone."""
    body = client.post("/workflows/run", json=_time_payload({})).json()
    assert body["is_success"] is True
    value = body["final_outputs"]["output_0"]["value"]
    # ISO 8601 starts with YYYY-
    assert re.match(r"^\d{4}-\d{2}-\d{2}T", value), f"Expected ISO timestamp, got: {value!r}"


def test_time_now_mode_explicit(client: TestClient):
    """mode='now' with YYYY-MM-DD format returns a date string."""
    body = client.post(
        "/workflows/run",
        json=_time_payload({"mode": "now", "timezone": "UTC", "format": "YYYY-MM-DD"}),
    ).json()
    assert body["is_success"] is True
    value = body["final_outputs"]["output_0"]["value"]
    assert re.match(r"^\d{4}-\d{2}-\d{2}$", value), value


def test_time_backward_compat_missing_mode(client: TestClient):
    """Old time nodes without a 'mode' field must still work as mode='now'."""
    # No 'mode' key in data at all
    body = client.post(
        "/workflows/run",
        json=_time_payload({"timezone": "UTC", "format": "YYYY-MM-DD"}),
    ).json()
    assert body["is_success"] is True
    value = body["final_outputs"]["output_0"]["value"]
    assert re.match(r"^\d{4}-\d{2}-\d{2}$", value), value


def test_time_now_mode_timestamp_format(client: TestClient):
    """Timestamp format returns a Unix epoch string."""
    body = client.post(
        "/workflows/run",
        json=_time_payload({"mode": "now", "format": "timestamp"}),
    ).json()
    assert body["is_success"] is True
    value = body["final_outputs"]["output_0"]["value"]
    assert value.isdigit(), f"Expected epoch int as string, got: {value!r}"


# ---------------------------------------------------------------------------
# mode="manual"
# ---------------------------------------------------------------------------


def test_time_manual_mode_iso_date(client: TestClient):
    """Manual mode with an ISO date string returns that date formatted."""
    body = client.post(
        "/workflows/run",
        json=_time_payload({
            "mode": "manual",
            "manualTime": "2024-06-15",
            "format": "YYYY-MM-DD",
        }),
    ).json()
    assert body["is_success"] is True
    assert body["final_outputs"]["output_0"]["value"] == "2024-06-15"


def test_time_manual_mode_iso_datetime(client: TestClient):
    """Manual mode with ISO datetime applies the format correctly."""
    body = client.post(
        "/workflows/run",
        json=_time_payload({
            "mode": "manual",
            "manualTime": "2024-06-15T10:30:00",
            "format": "MM/DD/YYYY",
        }),
    ).json()
    assert body["is_success"] is True
    assert body["final_outputs"]["output_0"]["value"] == "06/15/2024"


def test_time_manual_mode_us_date_format(client: TestClient):
    """MM/DD/YYYY input string is parsed correctly."""
    body = client.post(
        "/workflows/run",
        json=_time_payload({
            "mode": "manual",
            "manualTime": "12/25/2023",
            "format": "YYYY-MM-DD",
        }),
    ).json()
    assert body["is_success"] is True
    assert body["final_outputs"]["output_0"]["value"] == "2023-12-25"


def test_time_manual_mode_missing_manual_time_fails(client: TestClient):
    """mode='manual' without manualTime must produce a run error."""
    body = client.post(
        "/workflows/run",
        json=_time_payload({"mode": "manual", "format": "ISO"}),
    ).json()
    assert body["is_success"] is False
    assert body["error"] is not None


def test_time_manual_mode_bad_time_string_fails(client: TestClient):
    """An unparseable manualTime string must produce a run error."""
    body = client.post(
        "/workflows/run",
        json=_time_payload({
            "mode": "manual",
            "manualTime": "not-a-date",
            "format": "ISO",
        }),
    ).json()
    assert body["is_success"] is False
    assert body["error"] is not None


# ---------------------------------------------------------------------------
# Validation: invalid enum values in time node fields
# ---------------------------------------------------------------------------


def test_time_invalid_mode_enum_rejected_by_validation(client: TestClient):
    """Supplying an unknown mode value is caught at validation time."""
    payload = _time_payload({"mode": "realtime"})
    body = client.post("/workflows/validate", json=payload).json()
    assert body["is_valid"] is False
    codes = [e["code"] for e in body["errors"]]
    assert "invalid_enum_value" in codes


def test_time_invalid_format_enum_rejected_by_validation(client: TestClient):
    """Supplying an unknown format value is caught at validation time."""
    payload = _time_payload({"format": "RFC2822"})
    body = client.post("/workflows/validate", json=payload).json()
    assert body["is_valid"] is False
    codes = [e["code"] for e in body["errors"]]
    assert "invalid_enum_value" in codes
