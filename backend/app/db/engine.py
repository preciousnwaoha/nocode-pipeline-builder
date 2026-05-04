"""
Database engine and session factory.

Dev default: SQLite via aiosqlite (file: ./nocode_pipeline.db).
Prod: set DATABASE_URL=postgresql+asyncpg://... in .env to switch to PostgreSQL.

For SQLite (local dev): tables are created on startup via create_all.
For PostgreSQL (pgvector prod): run `alembic upgrade head` — Alembic owns the schema.
"""
from __future__ import annotations

from sqlalchemy.ext.asyncio import AsyncSession, async_sessionmaker, create_async_engine
from sqlalchemy.orm import DeclarativeBase

from app.core.config import settings

DATABASE_URL = settings.database_url

engine = create_async_engine(DATABASE_URL, echo=False, future=True)

AsyncSessionLocal: async_sessionmaker[AsyncSession] = async_sessionmaker(
    engine,
    expire_on_commit=False,
    class_=AsyncSession,
)


class Base(DeclarativeBase):
    pass


async def init_db() -> None:
    """
    Create all tables on startup.

    SQLite (local dev): detects schema drift (e.g. newly added columns) and
    drops + recreates all tables automatically. This avoids silent failures when
    the ORM model gains new columns but the on-disk file was created with an
    older schema.

    PostgreSQL (prod): create_all is skipped — Alembic owns the schema.
    Run `alembic upgrade head` before starting the server.
    """
    import app.db.models  # noqa: F401 — registers models with Base.metadata

    is_sqlite = DATABASE_URL.startswith("sqlite")

    if not is_sqlite:
        # PostgreSQL path — Alembic manages the schema, nothing to do here.
        return

    async with engine.begin() as conn:
        # Check for schema drift by inspecting the actual columns on disk.
        schema_ok = await conn.run_sync(_sqlite_schema_matches)
        if not schema_ok:
            import logging
            logging.getLogger(__name__).warning(
                "SQLite schema is out of date — dropping and recreating all tables. "
                "This is safe for local development. Run the server again if needed."
            )
            await conn.run_sync(Base.metadata.drop_all)

        await conn.run_sync(Base.metadata.create_all)


def _sqlite_schema_matches(sync_conn) -> bool:
    """
    Return True if every column in every ORM model exists in the on-disk SQLite
    database. Returns True (vacuously) if no tables exist yet.
    """
    from sqlalchemy import inspect, text
    inspector = inspect(sync_conn)
    existing_tables = inspector.get_table_names()

    for table in Base.metadata.sorted_tables:
        if table.name not in existing_tables:
            continue  # table doesn't exist yet — create_all will add it
        existing_cols = {col["name"] for col in inspector.get_columns(table.name)}
        model_cols = {col.name for col in table.columns}
        if not model_cols.issubset(existing_cols):
            return False  # at least one column is missing
    return True


async def get_session() -> AsyncSession:
    """FastAPI dependency — yields one session per request."""
    async with AsyncSessionLocal() as session:
        yield session
