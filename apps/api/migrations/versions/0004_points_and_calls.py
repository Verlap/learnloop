"""points of each topic and calls of each generation

Revision ID: 0004
Revises: 0003
"""

import sqlalchemy as sa
from alembic import op
from sqlalchemy.dialects import postgresql

revision: str = "0004"
down_revision: str | None = "0003"
branch_labels: str | None = None
depends_on: str | None = None


def upgrade() -> None:
    # The defaults are only for the rows that already exist.
    op.add_column(
        "topics", sa.Column("points", postgresql.JSONB(), nullable=False, server_default="[]")
    )
    op.alter_column("topics", "points", server_default=None)
    op.add_column(
        "generation_requests", sa.Column("calls", sa.Integer(), nullable=False, server_default="2")
    )
    op.alter_column("generation_requests", "calls", server_default=None)


def downgrade() -> None:
    op.drop_column("generation_requests", "calls")
    op.drop_column("topics", "points")
