"""
Test configuration — in-memory DB isolation.

The engine/session are patched at module level BEFORE app.main is imported.
This ensures:
  • init_db() (called by the lifespan) creates tables in memory, not on disk
  • get_session() (FastAPI dependency) returns in-memory sessions
  • WorkflowNodeExecutor (uses _db_engine.AsyncSessionLocal) uses in-memory sessions
  • nocode_pipeline.db is never touched during test runs
"""
import pytest
from sqlalchemy.ext.asyncio import AsyncSession, async_sessionmaker, create_async_engine
from sqlalchemy.pool import StaticPool

# ---------------------------------------------------------------------------
# Patch the DB module BEFORE importing the app
# ---------------------------------------------------------------------------
import app.db.engine as _db_module
import app.db.models  # noqa: F401 — registers ORM models with Base.metadata

_TEST_ENGINE = create_async_engine(
    "sqlite+aiosqlite:///:memory:",
    connect_args={"check_same_thread": False},
    poolclass=StaticPool,
)
_TEST_SESSION: async_sessionmaker[AsyncSession] = async_sessionmaker(
    _TEST_ENGINE,
    expire_on_commit=False,
    class_=AsyncSession,
)

# Replace module-level objects — all code that references these will use the test DB
_db_module.engine = _TEST_ENGINE
_db_module.AsyncSessionLocal = _TEST_SESSION

# ---------------------------------------------------------------------------
# Now it's safe to import the app
# ---------------------------------------------------------------------------
from fastapi.testclient import TestClient  # noqa: E402

from app.main import app  # noqa: E402


@pytest.fixture(scope="session")
def started_app():
    """
    Start the app once per test session.
    The lifespan calls init_db() which creates tables in the in-memory engine.
    """
    with TestClient(app) as client:
        yield client


@pytest.fixture
def client(started_app) -> TestClient:
    """Per-test fixture — reuses the already-started in-memory app."""
    return started_app
