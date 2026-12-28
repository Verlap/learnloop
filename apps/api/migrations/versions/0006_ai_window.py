"""when the 24 hours of AI use of each person started

Revision ID: 0006
Revises: 0005
"""

import sqlalchemy as sa
from alembic import op

revision: str = "0006"
down_revision: str | None = "0005"
branch_labels: str | None = None
depends_on: str | None = None


def upgrade() -> None:
    # Null: the use made with the rolling limit is forgiven, and the next call starts a window.
    op.add_column("users", sa.Column("ai_window_start", sa.DateTime(timezone=True), nullable=True))


def downgrade() -> None:
    op.drop_column("users", "ai_window_start")
