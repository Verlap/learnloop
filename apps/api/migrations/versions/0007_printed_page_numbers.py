"""take the printed page numbers out of the PDFs that were already saved

Revision ID: 0007
Revises: 0006
"""

import re

import sqlalchemy as sa
from alembic import op

revision: str = "0007"
down_revision: str | None = "0006"
branch_labels: str | None = None
depends_on: str | None = None


def upgrade() -> None:
    connection = op.get_bind()
    sections = connection.execute(
        sa.text("SELECT id, material_id, page, text FROM sections WHERE page IS NOT NULL")
    ).all()
    for section_id, material_id, page, text in sections:
        # Only the plain number, alone in the first or the last line.
        cleaned = re.sub(rf"\A{page}\s*\n|\n\s*{page}\Z", "", text).strip()
        if not cleaned or cleaned == text:
            continue
        connection.execute(
            sa.text("UPDATE sections SET text = :text WHERE id = :id"),
            {"text": cleaned, "id": section_id},
        )
        connection.execute(
            sa.text("UPDATE materials SET chars = chars - :removed WHERE id = :id"),
            {"removed": len(text) - len(cleaned), "id": material_id},
        )


def downgrade() -> None:
    """The numbers are not put back: each section still has its page."""
