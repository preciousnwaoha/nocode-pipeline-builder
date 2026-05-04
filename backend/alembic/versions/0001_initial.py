"""Initial schema — workflows, runs, node_runs, knowledge_bases

Revision ID: 0001
Revises:
Create Date: 2026-05-04
"""
from __future__ import annotations

from alembic import op
import sqlalchemy as sa

revision = "0001"
down_revision = None
branch_labels = None
depends_on = None


def upgrade() -> None:
    op.create_table(
        "workflows",
        sa.Column("id", sa.String, primary_key=True),
        sa.Column("name", sa.String, nullable=False),
        sa.Column("description", sa.Text, nullable=True),
        sa.Column("definition", sa.JSON, nullable=False),
        sa.Column("created_at", sa.DateTime(timezone=True), nullable=True),
        sa.Column("updated_at", sa.DateTime(timezone=True), nullable=True),
    )

    op.create_table(
        "runs",
        sa.Column("id", sa.String, primary_key=True),
        sa.Column("workflow_id", sa.String,
                  sa.ForeignKey("workflows.id", ondelete="SET NULL"), nullable=True),
        sa.Column("status", sa.String, nullable=False),
        sa.Column("definition", sa.JSON, nullable=True),
        sa.Column("final_outputs", sa.JSON, nullable=True),
        sa.Column("error", sa.Text, nullable=True),
        sa.Column("started_at", sa.DateTime(timezone=True), nullable=True),
        sa.Column("completed_at", sa.DateTime(timezone=True), nullable=True),
    )
    op.create_index("ix_runs_workflow_id", "runs", ["workflow_id"])

    op.create_table(
        "node_runs",
        sa.Column("id", sa.String, primary_key=True),
        sa.Column("run_id", sa.String,
                  sa.ForeignKey("runs.id", ondelete="CASCADE"), nullable=False),
        sa.Column("node_id", sa.String, nullable=False),
        sa.Column("node_type", sa.String, nullable=False),
        sa.Column("status", sa.String, nullable=False),
        sa.Column("outputs", sa.JSON, nullable=True),
        sa.Column("error", sa.Text, nullable=True),
        sa.Column("model", sa.String, nullable=True),
        sa.Column("provider", sa.String, nullable=True),
        sa.Column("token_usage", sa.JSON, nullable=True),
        sa.Column("cost_estimate", sa.Float, nullable=True),
    )
    op.create_index("ix_node_runs_run_id", "node_runs", ["run_id"])

    op.create_table(
        "knowledge_bases",
        sa.Column("id", sa.String, primary_key=True),
        sa.Column("name", sa.String, nullable=False),
        sa.Column("description", sa.Text, nullable=True),
        sa.Column("embedding_model", sa.String, nullable=False),
        sa.Column("chunk_size", sa.Integer, nullable=False, server_default="512"),
        sa.Column("chunk_overlap", sa.Integer, nullable=False, server_default="50"),
        sa.Column("doc_count", sa.Integer, nullable=False, server_default="0"),
        sa.Column("chunk_count", sa.Integer, nullable=False, server_default="0"),
        sa.Column("created_at", sa.DateTime(timezone=True), nullable=True),
        sa.Column("updated_at", sa.DateTime(timezone=True), nullable=True),
    )


def downgrade() -> None:
    op.drop_table("knowledge_bases")
    op.drop_index("ix_node_runs_run_id", "node_runs")
    op.drop_table("node_runs")
    op.drop_index("ix_runs_workflow_id", "runs")
    op.drop_table("runs")
    op.drop_table("workflows")
