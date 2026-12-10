"""seguir organizador

Revision ID: e5b8f29a6c13
Revises: d2a6e1f73c90
Create Date: 2026-12-10 22:45:00.000000

"""
from collections.abc import Sequence

import sqlalchemy as sa
from alembic import op

revision: str = "e5b8f29a6c13"
down_revision: str | Sequence[str] | None = "d2a6e1f73c90"
branch_labels: str | Sequence[str] | None = None
depends_on: str | Sequence[str] | None = None


def upgrade() -> None:
    op.create_table(
        "follows",
        sa.Column("id", sa.BigInteger(), sa.Identity(always=True), primary_key=True),
        sa.Column("follower_id", sa.BigInteger(), sa.ForeignKey("users.id", ondelete="CASCADE"), nullable=False),
        sa.Column("organizer_id", sa.BigInteger(), sa.ForeignKey("users.id", ondelete="CASCADE"), nullable=False),
        sa.Column("created_at", sa.DateTime(timezone=True), server_default=sa.func.now(), nullable=False),
        sa.UniqueConstraint("follower_id", "organizer_id", name="uq_follow_follower_organizer"),
    )
    op.create_index("idx_follows_follower", "follows", ["follower_id", "id"])
    op.create_index("idx_follows_organizer", "follows", ["organizer_id"])


def downgrade() -> None:
    op.drop_index("idx_follows_organizer", table_name="follows")
    op.drop_index("idx_follows_follower", table_name="follows")
    op.drop_table("follows")
