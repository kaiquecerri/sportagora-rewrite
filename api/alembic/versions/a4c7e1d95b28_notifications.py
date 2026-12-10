"""notifications and reminders

Revision ID: a4c7e1d95b28
Revises: f3a0d6e92c57
Create Date: 2026-12-13 22:00:00.000000

"""
from collections.abc import Sequence

import sqlalchemy as sa

from alembic import op

revision: str = "a4c7e1d95b28"
down_revision: str | Sequence[str] | None = "f3a0d6e92c57"
branch_labels: str | Sequence[str] | None = None
depends_on: str | Sequence[str] | None = None


def upgrade() -> None:
    op.create_table(
        "notifications",
        sa.Column("id", sa.BigInteger(), sa.Identity(always=True), primary_key=True),
        sa.Column("user_id", sa.BigInteger(), sa.ForeignKey("users.id", ondelete="CASCADE"), nullable=False),
        sa.Column("title", sa.String(120), nullable=False),
        sa.Column("body", sa.String(400), nullable=False),
        sa.Column("link", sa.String(200)),
        sa.Column("send_email", sa.Boolean(), nullable=False, server_default=sa.false()),
        sa.Column("emailed_at", sa.DateTime(timezone=True)),
        sa.Column("read_at", sa.DateTime(timezone=True)),
        sa.Column("created_at", sa.DateTime(timezone=True), server_default=sa.func.now(), nullable=False),
    )
    op.create_index("idx_notifications_user", "notifications", ["user_id", "created_at"])
    op.create_index(
        "idx_notifications_email_pending", "notifications", ["id"],
        postgresql_where=sa.text("send_email AND emailed_at IS NULL"),
    )
    op.add_column("registrations", sa.Column("reminded_at", sa.DateTime(timezone=True), nullable=True))


def downgrade() -> None:
    op.drop_column("registrations", "reminded_at")
    op.drop_table("notifications")
