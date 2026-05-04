"""Add vector_chunks table with pgvector HNSW index

Revision ID: 0002
Revises: 0001
Create Date: 2026-05-04

Requires the pgvector extension in PostgreSQL (pre-installed in pgvector/pgvector Docker image).
Supports 1536-dim embeddings (text-embedding-3-small, text-embedding-ada-002).
"""
from __future__ import annotations

from alembic import op
import sqlalchemy as sa

revision = "0002"
down_revision = "0001"
branch_labels = None
depends_on = None


def upgrade() -> None:
    # Enable pgvector extension
    op.execute("CREATE EXTENSION IF NOT EXISTS vector")

    op.create_table(
        "vector_chunks",
        sa.Column("id", sa.String, primary_key=True),
        sa.Column("kb_id", sa.String, nullable=False),
        sa.Column("doc_id", sa.String, nullable=False),
        sa.Column("chunk_index", sa.Integer, nullable=False),
        sa.Column("text", sa.Text, nullable=False),
        sa.Column("metadata", sa.JSON, nullable=True),
        sa.Column("embedding", sa.Text, nullable=False),  # placeholder — altered below
    )

    # Change embedding to the vector(1536) type (not expressible via SA Column natively)
    op.execute("ALTER TABLE vector_chunks ALTER COLUMN embedding TYPE vector(1536) USING embedding::vector(1536)")

    # Indexes
    op.create_index("ix_vector_chunks_kb_id", "vector_chunks", ["kb_id"])
    op.create_index("ix_vector_chunks_kb_doc", "vector_chunks", ["kb_id", "doc_id"])
    # HNSW index for fast approximate nearest-neighbour cosine search
    op.execute(
        "CREATE INDEX ix_vector_chunks_hnsw ON vector_chunks "
        "USING hnsw (embedding vector_cosine_ops)"
    )


def downgrade() -> None:
    op.execute("DROP INDEX IF EXISTS ix_vector_chunks_hnsw")
    op.drop_index("ix_vector_chunks_kb_doc", "vector_chunks")
    op.drop_index("ix_vector_chunks_kb_id", "vector_chunks")
    op.drop_table("vector_chunks")
