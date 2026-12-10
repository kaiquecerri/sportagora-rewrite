"""waitlist_entries (lista de espera por ingresso)

Revision ID: d7a1c5e93f62
Revises: c6e9a3b72d40
Create Date: 2026-12-16 10:00:00.000000

"""
from collections.abc import Sequence

import sqlalchemy as sa

from alembic import op

revision: str = "d7a1c5e93f62"
down_revision: str | Sequence[str] | None = "c6e9a3b72d40"
branch_labels: str | Sequence[str] | None = None
depends_on: str | Sequence[str] | None = None


def upgrade() -> None:
    op.create_table(
        "waitlist_entries",
        sa.Column("id", sa.BigInteger(), sa.Identity(always=True), primary_key=True),
        sa.Column("ticket_id", sa.BigInteger(), sa.ForeignKey("tickets.id", ondelete="CASCADE"), nullable=False),
        sa.Column("user_id", sa.BigInteger(), sa.ForeignKey("users.id", ondelete="CASCADE"), nullable=False),
        sa.Column("created_at", sa.DateTime(timezone=True), server_default=sa.func.now(), nullable=False),
        sa.UniqueConstraint("ticket_id", "user_id", name="uq_waitlist_ticket_user"),
    )
    op.create_index("idx_waitlist_ticket_id", "waitlist_entries", ["ticket_id", "id"])
    op.create_index("idx_waitlist_user", "waitlist_entries", ["user_id"])


def downgrade() -> None:
    op.drop_table("waitlist_entries")
