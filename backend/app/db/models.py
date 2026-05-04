"""
ORM models for workflow persistence.

WorkflowModel      — a saved workflow (name + definition JSON)
RunModel           — a record of one pipeline execution
NodeRunModel       — per-node result within a run
KnowledgeBaseModel — a named vector store collection (persistent RAG asset)
VectorChunkModel   — chunk storage for the pgvector backend (not used by chroma/pinecone)
"""
from __future__ import annotations

from datetime import datetime, timezone
from typing import Any

from sqlalchemy import DateTime, Float, ForeignKey, Integer, String, Text
from sqlalchemy.orm import Mapped, mapped_column, relationship
from sqlalchemy.types import JSON

from app.db.engine import Base


def _now() -> datetime:
    return datetime.now(timezone.utc)


class WorkflowModel(Base):
    __tablename__ = "workflows"

    id: Mapped[str] = mapped_column(String, primary_key=True)
    name: Mapped[str] = mapped_column(String, nullable=False)
    description: Mapped[str | None] = mapped_column(Text, nullable=True)
    definition: Mapped[Any] = mapped_column(JSON, nullable=False, default=dict)
    created_at: Mapped[datetime] = mapped_column(DateTime(timezone=True), default=_now)
    updated_at: Mapped[datetime] = mapped_column(DateTime(timezone=True), default=_now, onupdate=_now)

    runs: Mapped[list[RunModel]] = relationship(
        "RunModel",
        back_populates="workflow",
        cascade="all, delete-orphan",
        passive_deletes=True,
    )


class RunModel(Base):
    __tablename__ = "runs"

    id: Mapped[str] = mapped_column(String, primary_key=True)
    # nullable — ad-hoc runs (not saved as a workflow) have no workflow_id
    workflow_id: Mapped[str | None] = mapped_column(
        String,
        ForeignKey("workflows.id", ondelete="SET NULL"),
        nullable=True,
        index=True,
    )
    status: Mapped[str] = mapped_column(String, nullable=False)  # success | error
    # JSON snapshot of the WorkflowDefinition that was executed
    definition: Mapped[Any] = mapped_column(JSON, nullable=True)
    final_outputs: Mapped[Any] = mapped_column(JSON, nullable=True)
    error: Mapped[str | None] = mapped_column(Text, nullable=True)
    started_at: Mapped[datetime | None] = mapped_column(DateTime(timezone=True), nullable=True)
    completed_at: Mapped[datetime | None] = mapped_column(DateTime(timezone=True), nullable=True)

    workflow: Mapped[WorkflowModel | None] = relationship("WorkflowModel", back_populates="runs")
    node_runs: Mapped[list[NodeRunModel]] = relationship(
        "NodeRunModel",
        back_populates="run",
        cascade="all, delete-orphan",
    )


class NodeRunModel(Base):
    __tablename__ = "node_runs"

    id: Mapped[str] = mapped_column(String, primary_key=True)
    run_id: Mapped[str] = mapped_column(
        String,
        ForeignKey("runs.id", ondelete="CASCADE"),
        nullable=False,
        index=True,
    )
    node_id: Mapped[str] = mapped_column(String, nullable=False)
    node_type: Mapped[str] = mapped_column(String, nullable=False)
    status: Mapped[str] = mapped_column(String, nullable=False)  # success | error
    outputs: Mapped[Any] = mapped_column(JSON, nullable=True)
    error: Mapped[str | None] = mapped_column(Text, nullable=True)
    # LLM-specific metadata — null for non-LLM nodes
    model: Mapped[str | None] = mapped_column(String, nullable=True)
    provider: Mapped[str | None] = mapped_column(String, nullable=True)
    token_usage: Mapped[Any] = mapped_column(JSON, nullable=True)
    # e.g. {"input_tokens": 150, "output_tokens": 45, "total_tokens": 195}
    cost_estimate: Mapped[float | None] = mapped_column(Float, nullable=True)

    run: Mapped[RunModel] = relationship("RunModel", back_populates="node_runs")


class KnowledgeBaseModel(Base):
    """
    A named vector store collection — a persistent RAG asset.

    Chunk data lives inside the vector store (ChromaDB / pgvector).
    This model tracks identity, configuration, and denormalised counters.
    doc_count and chunk_count are incremented by vectorUpsert runs and
    reset to 0 when chunks are cleared.
    """
    __tablename__ = "knowledge_bases"

    id:              Mapped[str]      = mapped_column(String,              primary_key=True)
    name:            Mapped[str]      = mapped_column(String,              nullable=False)
    description:     Mapped[str|None] = mapped_column(Text,                nullable=True)
    embedding_model: Mapped[str]      = mapped_column(String,              nullable=False)
    chunk_size:      Mapped[int]      = mapped_column(Integer,             nullable=False, default=512)
    chunk_overlap:   Mapped[int]      = mapped_column(Integer,             nullable=False, default=50)
    doc_count:       Mapped[int]      = mapped_column(Integer,             nullable=False, default=0)
    chunk_count:     Mapped[int]      = mapped_column(Integer,             nullable=False, default=0)
    created_at:      Mapped[datetime] = mapped_column(DateTime(timezone=True), default=_now)
    updated_at:      Mapped[datetime] = mapped_column(DateTime(timezone=True), default=_now, onupdate=_now)


def _vector_type():
    """Return pgvector Vector(1536) type. Lazy import so SQLite dev path doesn't require pgvector."""
    try:
        from pgvector.sqlalchemy import Vector
        return Vector(1536)
    except ImportError:
        # Fallback for environments without pgvector installed (pure SQLite dev).
        # VectorChunkModel won't be queried in that case.
        from sqlalchemy import LargeBinary
        return LargeBinary


class VectorChunkModel(Base):
    """
    Chunk storage for the pgvector backend.

    Not used by ChromaDB (local dev) or Pinecone — those backends manage
    their own storage. Only present in the schema when DATABASE_URL points
    at a PostgreSQL instance with the pgvector extension installed.

    embedding is vector(1536) — supports text-embedding-3-small and ada-002.
    For 3-large (3072-dim), a schema migration is required.
    """
    __tablename__ = "vector_chunks"

    id:          Mapped[str] = mapped_column(String,  primary_key=True)
    kb_id:       Mapped[str] = mapped_column(String,  nullable=False, index=True)
    doc_id:      Mapped[str] = mapped_column(String,  nullable=False)
    chunk_index: Mapped[int] = mapped_column(Integer, nullable=False)
    text:        Mapped[str] = mapped_column(Text,    nullable=False)
    metadata_:   Mapped[Any] = mapped_column("metadata", JSON, nullable=True)
    # pgvector column — type resolved lazily so the model file loads on SQLite too
    embedding:   Mapped[Any] = mapped_column(_vector_type(), nullable=False)
