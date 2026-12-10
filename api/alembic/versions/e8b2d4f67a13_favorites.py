"""favorites (eventos salvos)

Revision ID: e8b2d4f67a13
Revises: d7a1c5e93f62
Create Date: 2026-12-17 10:00:00.000000

"""
from collections.abc import Sequence

import sqlalchemy as sa

from alembic import op

revision: str = "e8b2d4f67a13"
down_revision: str | Sequence[str] | None = "d7a1c5e93f62"
branch_labels: str | Sequence[str] | None = None
depends_on: str | Sequence[str] | None = None


def upgrade() -> None:
    op.create_table(
        "favorites",
        sa.Column("id", sa.BigInteger(), sa.Identity(always=True), primary_key=True),
        sa.Column("user_id", sa.BigInteger(), sa.ForeignKey("users.id", ondelete="CASCADE"), nullable=False),
        sa.Column("event_id", sa.BigInteger(), sa.ForeignKey("events.id", ondelete="CASCADE"), nullable=False),
        sa.Column("created_at", sa.DateTime(timezone=True), server_default=sa.func.now(), nullable=False),
        sa.UniqueConstraint("user_id", "event_id", name="uq_favorite_user_event"),
    )
    op.create_index("idx_favorites_user_id", "favorites", ["user_id", "id"])
    op.create_index("idx_favorites_event", "favorites", ["event_id"])


def downgrade() -> None:
    op.drop_table("favorites")
