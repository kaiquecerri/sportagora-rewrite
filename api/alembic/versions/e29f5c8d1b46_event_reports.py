"""event reports

Revision ID: e29f5c8d1b46
Revises: d18e4b7c9a35
Create Date: 2026-12-13 18:00:00.000000

"""
from collections.abc import Sequence

import sqlalchemy as sa

from alembic import op

revision: str = "e29f5c8d1b46"
down_revision: str | Sequence[str] | None = "d18e4b7c9a35"
branch_labels: str | Sequence[str] | None = None
depends_on: str | Sequence[str] | None = None


def upgrade() -> None:
    op.create_table(
        "event_reports",
        sa.Column("id", sa.BigInteger(), sa.Identity(always=True), primary_key=True),
        sa.Column("event_id", sa.BigInteger(), sa.ForeignKey("events.id", ondelete="CASCADE"), nullable=False),
        sa.Column("reporter_id", sa.BigInteger(), sa.ForeignKey("users.id", ondelete="CASCADE"), nullable=False),
        sa.Column("reason", sa.String(12), nullable=False),
        sa.Column("details", sa.String(500)),
        sa.Column("status", sa.String(10), nullable=False, server_default="aberta"),
        sa.Column("created_at", sa.DateTime(timezone=True), server_default=sa.func.now(), nullable=False),
        sa.Column("resolved_at", sa.DateTime(timezone=True)),
        sa.Column("resolved_by", sa.BigInteger(), sa.ForeignKey("users.id", ondelete="SET NULL")),
        sa.CheckConstraint("reason IN ('enganoso','ilegal','ofensivo','spam','outro')", name="ck_reports_reason"),
        sa.CheckConstraint("status IN ('aberta','resolvida','descartada')", name="ck_reports_status"),
        sa.UniqueConstraint("event_id", "reporter_id", name="uq_reports_event_reporter"),
    )
    op.create_index("idx_reports_status_created", "event_reports", ["status", "created_at"])


def downgrade() -> None:
    op.drop_table("event_reports")
