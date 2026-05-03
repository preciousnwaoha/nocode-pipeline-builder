"""
Database engine and session factory.

Dev: SQLite via aiosqlite  (file: ./nocode_pipeline.db next to the process CWD)
Prod: swap DATABASE_URL for postgresql+asyncpg://...

Tables are created on startup via create_all — no migration tool needed until
the schema stabilises, at which point Alembic can be added.
"""
from __future__ import annotations

from sqlalchemy.ext.asyncio import AsyncSession, async_sessionmaker, create_async_engine
from sqlalchemy.orm import DeclarativeBase

DATABASE_URL = "sqlite+aiosqlite:///./nocode_pipeline.db"
# # Production
# DATABASE_URL = "postgresql+asyncpg://user:pass@host/dbname"

engine = create_async_engine(DATABASE_URL, echo=False, future=True)

AsyncSessionLocal: async_sessionmaker[AsyncSession] = async_sessionmaker(
    engine,
    expire_on_commit=False,
    class_=AsyncSession,
)


class Base(DeclarativeBase):
    pass


async def init_db() -> None:
    """Create all tables if they don't exist. Called once at startup."""
    # Import models so Base.metadata knows about them before create_all
    import app.db.models  # noqa: F401
    async with engine.begin() as conn:
        await conn.run_sync(Base.metadata.create_all)


async def get_session() -> AsyncSession:
    """FastAPI dependency — yields one session per request."""
    async with AsyncSessionLocal() as session:
        yield session
