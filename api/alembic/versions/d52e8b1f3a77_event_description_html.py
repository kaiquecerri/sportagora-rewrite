"""event description as html

Revision ID: d52e8b1f3a77
Revises: c41d7a9e2b10
Create Date: 2026-12-10 12:00:00.000000

"""
import html
from collections.abc import Sequence

import sqlalchemy as sa

from alembic import op

revision: str = "d52e8b1f3a77"
down_revision: str | Sequence[str] | None = "c41d7a9e2b10"
branch_labels: str | Sequence[str] | None = None
depends_on: str | Sequence[str] | None = None


def _to_html(text: str) -> str:
    """Texto puro antigo -> parágrafos HTML (com os caracteres especiais escapados)."""
    paragraphs = [p for p in text.replace("\r\n", "\n").split("\n\n") if p.strip()]
    return "".join("<p>" + html.escape(p.strip()).replace("\n", "<br>") + "</p>" for p in paragraphs)


def upgrade() -> None:
    op.alter_column("events", "description", type_=sa.Text(), existing_nullable=False)
    conn = op.get_bind()
    rows = conn.execute(sa.text("SELECT id, description FROM events")).fetchall()
    for event_id, description in rows:
        if "<" not in description:  # ainda é texto puro
            conn.execute(
                sa.text("UPDATE events SET description = :d WHERE id = :i"),
                {"d": _to_html(description), "i": event_id},
            )


def downgrade() -> None:
    # Volta para String(5000): textos maiores seriam cortados, então truncamos antes.
    op.execute("UPDATE events SET description = left(description, 5000)")
    op.alter_column("events", "description", type_=sa.String(length=5000), existing_nullable=False)
