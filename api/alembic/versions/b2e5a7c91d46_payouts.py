"""payouts (repasses aos organizadores) e users.pix_key

Revision ID: b2e5a7c91d46
Revises: a1d4f6b89c35
Create Date: 2026-12-20 10:00:00.000000

"""
from collections.abc import Sequence

import sqlalchemy as sa

from alembic import op

revision: str = "b2e5a7c91d46"
down_revision: str | Sequence[str] | None = "a1d4f6b89c35"
branch_labels: str | Sequence[str] | None = None
depends_on: str | Sequence[str] | None = None


def upgrade() -> None:
    op.add_column("users", sa.Column("pix_key", sa.String(140)))
    op.create_table(
        "payouts",
        sa.Column("id", sa.BigInteger(), sa.Identity(always=True), primary_key=True),
        sa.Column("event_id", sa.BigInteger(), sa.ForeignKey("events.id", ondelete="RESTRICT"), nullable=False),
        sa.Column("user_id", sa.BigInteger(), sa.ForeignKey("users.id", ondelete="RESTRICT"), nullable=False),
        sa.Column("amount", sa.Numeric(10, 2), nullable=False),
        sa.Column("note", sa.String(200)),
        sa.Column("created_by", sa.BigInteger(), sa.ForeignKey("users.id", ondelete="SET NULL")),
        sa.Column("created_at", sa.DateTime(timezone=True), server_default=sa.func.now(), nullable=False),
        sa.CheckConstraint("amount > 0", name="amount_positive"),
    )
    op.create_index("idx_payouts_event", "payouts", ["event_id"])
    op.create_index("idx_payouts_user", "payouts", ["user_id"])


def downgrade() -> None:
    op.drop_table("payouts")
    op.drop_column("users", "pix_key")
