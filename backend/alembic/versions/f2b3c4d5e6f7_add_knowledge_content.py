"""add retained knowledge content for safe reindexing"""

from collections.abc import Sequence

import sqlalchemy as sa
from alembic import op

revision: str = "f2b3c4d5e6f7"
down_revision: str | Sequence[str] | None = "f1a2b3c4d5e6"
branch_labels: str | Sequence[str] | None = None
depends_on: str | Sequence[str] | None = None


def upgrade() -> None:
    op.add_column("knowledge_sources", sa.Column("content_text", sa.Text(), nullable=True))


def downgrade() -> None:
    op.drop_column("knowledge_sources", "content_text")
