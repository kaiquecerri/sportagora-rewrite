"""web push: inscricoes e marca de envio

Revision ID: f48c9d76e3a2
Revises: e37b8c65d2f1
Create Date: 2026-12-11 15:00:00.000000

"""
from collections.abc import Sequence

import sqlalchemy as sa
from alembic import op

revision: str = "f48c9d76e3a2"
down_revision: str | Sequence[str] | None = "e37b8c65d2f1"
branch_labels: str | Sequence[str] | None = None
depends_on: str | Sequence[str] | None = None


def upgrade() -> None:
    op.create_table(
        "push_subscriptions",
        sa.Column("id", sa.BigInteger(), sa.Identity(always=True), primary_key=True),
        sa.Column("user_id", sa.BigInteger(), sa.ForeignKey("users.id", ondelete="CASCADE"), nullable=False),
        sa.Column("endpoint", sa.Text(), nullable=False, unique=True),
        sa.Column("p256dh", sa.String(200), nullable=False),
        sa.Column("auth", sa.String(100), nullable=False),
        sa.Column("created_at", sa.DateTime(timezone=True), server_default=sa.func.now(), nullable=False),
    )
    op.create_index("idx_push_user", "push_subscriptions", ["user_id"])
    op.add_column("notifications", sa.Column("pushed_at", sa.DateTime(timezone=True), nullable=True))
    op.execute("UPDATE notifications SET pushed_at = now()")  # o que já existe não vira push


def downgrade() -> None:
    op.drop_column("notifications", "pushed_at")
    op.drop_table("push_subscriptions")
