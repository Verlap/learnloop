"""what each summary noted in the material and did not explain

Revision ID: 0005
Revises: 0004
"""

import sqlalchemy as sa
from alembic import op
from sqlalchemy.dialects import postgresql

revision: str = "0005"
down_revision: str | None = "0004"
branch_labels: str | None = None
depends_on: str | None = None


def upgrade() -> None:
    # The default is only for the rows that already exist.
    op.add_column(
        "summaries", sa.Column("missing", postgresql.JSONB(), nullable=False, server_default="[]")
    )
    op.alter_column("summaries", "missing", server_default=None)


def downgrade() -> None:
    op.drop_column("summaries", "missing")
