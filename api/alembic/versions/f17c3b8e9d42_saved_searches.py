"""busca salva com alerta

Revision ID: f17c3b8e9d42
Revises: e5b8f29a6c13
Create Date: 2026-12-10 23:10:00.000000

"""
from collections.abc import Sequence

import sqlalchemy as sa
from alembic import op

revision: str = "f17c3b8e9d42"
down_revision: str | Sequence[str] | None = "e5b8f29a6c13"
branch_labels: str | Sequence[str] | None = None
depends_on: str | Sequence[str] | None = None


def upgrade() -> None:
    op.create_table(
        "saved_searches",
        sa.Column("id", sa.BigInteger(), sa.Identity(always=True), primary_key=True),
        sa.Column("user_id", sa.BigInteger(), sa.ForeignKey("users.id", ondelete="CASCADE"), nullable=False),
        sa.Column("sport_id", sa.SmallInteger(), sa.ForeignKey("sports.id", ondelete="SET NULL"), nullable=True),
        sa.Column("uf", sa.String(2), nullable=True),
        sa.Column("city", sa.String(60), nullable=True),
        sa.Column("q", sa.String(100), nullable=True),
        sa.Column("created_at", sa.DateTime(timezone=True), server_default=sa.func.now(), nullable=False),
    )
    op.create_index("idx_saved_searches_user", "saved_searches", ["user_id", "id"])


def downgrade() -> None:
    op.drop_index("idx_saved_searches_user", table_name="saved_searches")
    op.drop_table("saved_searches")
