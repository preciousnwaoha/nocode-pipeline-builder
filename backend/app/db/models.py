"""
ORM models for workflow persistence.

WorkflowModel  — a saved workflow (name + definition JSON)
RunModel       — a record of one pipeline execution
NodeRunModel   — per-node result within a run
"""
from __future__ import annotations

from datetime import datetime, timezone
from typing import Any

from sqlalchemy import DateTime, ForeignKey, String, Text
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

    run: Mapped[RunModel] = relationship("RunModel", back_populates="node_runs")
