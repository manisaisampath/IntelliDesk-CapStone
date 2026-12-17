"""Create approval-gated assignment workflow tables."""

from collections.abc import Sequence

import sqlalchemy as sa
from alembic import op

from app.models.identity import UTCDateTime

revision: str = "g1a2b3c4d5e8"
down_revision: str | Sequence[str] | None = "f2b3c4d5e6f7"
branch_labels: str | Sequence[str] | None = None
depends_on: str | Sequence[str] | None = None


def upgrade() -> None:
    op.create_table(
        "assignment_approvals",
        sa.Column("id", sa.String(36), nullable=False),
        sa.Column("ticket_id", sa.String(36), nullable=False),
        sa.Column("proposer_id", sa.String(36), nullable=False),
        sa.Column("current_assignee_id", sa.String(36), nullable=True),
        sa.Column("proposed_assignee_id", sa.String(36), nullable=False),
        sa.Column("reason", sa.Text(), nullable=False),
        sa.Column("status", sa.String(20), nullable=False),
        sa.Column("reviewer_id", sa.String(36), nullable=True),
        sa.Column("review_comment", sa.Text(), nullable=True),
        sa.Column("execution_result", sa.Text(), nullable=True),
        sa.Column("created_at", UTCDateTime(), nullable=False),
        sa.Column("reviewed_at", UTCDateTime(), nullable=True),
        sa.CheckConstraint(
            "status IN ('pending', 'approved', 'rejected', 'expired')",
            name="ck_assignment_approval_status",
        ),
        sa.ForeignKeyConstraint(["ticket_id"], ["tickets.id"], ondelete="RESTRICT"),
        sa.ForeignKeyConstraint(["proposer_id"], ["users.id"], ondelete="RESTRICT"),
        sa.ForeignKeyConstraint(
            ["current_assignee_id"],
            ["users.id"],
            ondelete="RESTRICT",
        ),
        sa.ForeignKeyConstraint(
            ["proposed_assignee_id"],
            ["users.id"],
            ondelete="RESTRICT",
        ),
        sa.ForeignKeyConstraint(["reviewer_id"], ["users.id"], ondelete="RESTRICT"),
        sa.PrimaryKeyConstraint("id"),
    )
    op.create_index(
        "ix_assignment_approvals_ticket_status",
        "assignment_approvals",
        ["ticket_id", "status"],
    )
    op.create_index(
        "ix_assignment_approvals_proposer_status",
        "assignment_approvals",
        ["proposer_id", "status"],
    )


def downgrade() -> None:
    op.drop_index(
        "ix_assignment_approvals_proposer_status",
        table_name="assignment_approvals",
    )
    op.drop_index(
        "ix_assignment_approvals_ticket_status",
        table_name="assignment_approvals",
    )
    op.drop_table("assignment_approvals")
