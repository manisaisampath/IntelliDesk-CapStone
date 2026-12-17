"""create AI knowledge and prediction tables

Revision ID: f1a2b3c4d5e6
Revises: e0d55bc0bfc6
"""

from collections.abc import Sequence

import sqlalchemy as sa
from alembic import op

from app.models.identity import UTCDateTime

revision: str = "f1a2b3c4d5e6"
down_revision: str | Sequence[str] | None = "e0d55bc0bfc6"
branch_labels: str | Sequence[str] | None = None
depends_on: str | Sequence[str] | None = None


def upgrade() -> None:
    op.create_table(
        "knowledge_sources",
        sa.Column("id", sa.String(36), nullable=False),
        sa.Column("title", sa.String(255), nullable=False),
        sa.Column("format", sa.String(20), nullable=False),
        sa.Column("version", sa.String(80), nullable=False),
        sa.Column("status", sa.String(20), nullable=False),
        sa.Column("uploaded_by", sa.String(36), nullable=False),
        sa.Column("content_hash", sa.String(64), nullable=False),
        sa.Column("failure_reason", sa.String(255), nullable=True),
        sa.Column("created_at", UTCDateTime(), nullable=False),
        sa.Column("updated_at", UTCDateTime(), nullable=False),
        sa.CheckConstraint("format IN ('md', 'markdown', 'txt', 'pdf')", name="ck_knowledge_format"),
        sa.CheckConstraint("status IN ('pending', 'indexed', 'active', 'inactive', 'failed')", name="ck_knowledge_status"),
        sa.ForeignKeyConstraint(["uploaded_by"], ["users.id"], ondelete="RESTRICT"),
        sa.PrimaryKeyConstraint("id"),
    )
    op.create_index("ix_knowledge_sources_status", "knowledge_sources", ["status"])
    op.create_table(
        "knowledge_chunks",
        sa.Column("id", sa.String(36), nullable=False),
        sa.Column("source_id", sa.String(36), nullable=False),
        sa.Column("chunk_index", sa.Integer(), nullable=False),
        sa.Column("text", sa.Text(), nullable=False),
        sa.Column("metadata_json", sa.JSON(), nullable=True),
        sa.Column("created_at", UTCDateTime(), nullable=False),
        sa.ForeignKeyConstraint(["source_id"], ["knowledge_sources.id"], ondelete="CASCADE"),
        sa.PrimaryKeyConstraint("id"),
    )
    op.create_index("ix_knowledge_chunks_source", "knowledge_chunks", ["source_id"])
    op.create_table(
        "ai_predictions",
        sa.Column("id", sa.String(36), nullable=False),
        sa.Column("ticket_id", sa.String(36), nullable=False),
        sa.Column("prediction_type", sa.String(30), nullable=False),
        sa.Column("predicted_value", sa.String(100), nullable=False),
        sa.Column("confidence", sa.Float(), nullable=True),
        sa.Column("model_version", sa.String(100), nullable=False),
        sa.Column("review_status", sa.String(30), nullable=False),
        sa.Column("reviewer_id", sa.String(36), nullable=True),
        sa.Column("created_at", UTCDateTime(), nullable=False),
        sa.CheckConstraint("prediction_type IN ('classification', 'priority', 'sentiment')", name="ck_prediction_type"),
        sa.ForeignKeyConstraint(["ticket_id"], ["tickets.id"], ondelete="RESTRICT"),
        sa.ForeignKeyConstraint(["reviewer_id"], ["users.id"], ondelete="RESTRICT"),
        sa.PrimaryKeyConstraint("id"),
    )
    op.create_index("ix_ai_predictions_ticket_created", "ai_predictions", ["ticket_id", "created_at"])


def downgrade() -> None:
    op.drop_index("ix_ai_predictions_ticket_created", table_name="ai_predictions")
    op.drop_table("ai_predictions")
    op.drop_index("ix_knowledge_chunks_source", table_name="knowledge_chunks")
    op.drop_table("knowledge_chunks")
    op.drop_index("ix_knowledge_sources_status", table_name="knowledge_sources")
    op.drop_table("knowledge_sources")
