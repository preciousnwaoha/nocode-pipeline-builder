"""
Test configuration.

Uses TestClient as a context manager so the FastAPI lifespan fires,
which calls init_db() and creates the SQLite tables before any test runs.

A session-scoped "started_app" fixture initialises the DB once per test session,
and the per-test "client" fixture reuses it.
"""
import pytest
from fastapi.testclient import TestClient

from app.main import app


@pytest.fixture(scope="session")
def started_app():
    """Start the app once for the whole test session (triggers init_db via lifespan)."""
    with TestClient(app) as client:
        yield client


@pytest.fixture
def client(started_app) -> TestClient:
    """Per-test fixture — reuses the already-started app client."""
    return started_app
