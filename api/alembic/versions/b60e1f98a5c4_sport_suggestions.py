"""sugestoes de esporte e o esporte 'Outro'

Revision ID: b60e1f98a5c4
Revises: a59d0e87f4b3
Create Date: 2026-12-11 18:00:00.000000

"""
from collections.abc import Sequence

import sqlalchemy as sa
from alembic import op

revision: str = "b60e1f98a5c4"
down_revision: str | Sequence[str] | None = "a59d0e87f4b3"
branch_labels: str | Sequence[str] | None = None
depends_on: str | Sequence[str] | None = None


def upgrade() -> None:
    op.create_table(
        "sport_suggestions",
        sa.Column("id", sa.BigInteger(), sa.Identity(always=True), primary_key=True),
        sa.Column("user_id", sa.BigInteger(), sa.ForeignKey("users.id", ondelete="CASCADE"), nullable=False),
        sa.Column("name", sa.String(30), nullable=False),
        sa.Column("status", sa.String(10), server_default="pendente", nullable=False),
        sa.Column("created_at", sa.DateTime(timezone=True), server_default=sa.func.now(), nullable=False),
        sa.CheckConstraint("status IN ('pendente','aprovada','recusada')", name="ck_sport_suggestions_status"),
    )
    op.create_index("idx_sport_suggestions_status", "sport_suggestions", ["status", "id"])
    op.execute("INSERT INTO sports (name) VALUES ('Outro') ON CONFLICT (name) DO NOTHING")


def downgrade() -> None:
    op.drop_table("sport_suggestions")
