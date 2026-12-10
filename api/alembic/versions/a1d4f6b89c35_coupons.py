"""coupons (cupons de desconto por evento) e registrations.coupon_id

Revision ID: a1d4f6b89c35
Revises: f9c3e5a78b24
Create Date: 2026-12-19 10:00:00.000000

"""
from collections.abc import Sequence

import sqlalchemy as sa

from alembic import op

revision: str = "a1d4f6b89c35"
down_revision: str | Sequence[str] | None = "f9c3e5a78b24"
branch_labels: str | Sequence[str] | None = None
depends_on: str | Sequence[str] | None = None


def upgrade() -> None:
    op.create_table(
        "coupons",
        sa.Column("id", sa.BigInteger(), sa.Identity(always=True), primary_key=True),
        sa.Column("event_id", sa.BigInteger(), sa.ForeignKey("events.id", ondelete="CASCADE"), nullable=False),
        sa.Column("code", sa.String(20), nullable=False),
        sa.Column("percent", sa.SmallInteger(), nullable=False),
        sa.Column("max_uses", sa.Integer()),
        sa.Column("expires_at", sa.DateTime(timezone=True)),
        sa.Column("active", sa.Boolean(), server_default=sa.true(), nullable=False),
        sa.Column("created_at", sa.DateTime(timezone=True), server_default=sa.func.now(), nullable=False),
        sa.UniqueConstraint("event_id", "code", name="uq_coupon_event_code"),
        sa.CheckConstraint("percent BETWEEN 1 AND 100", name="percent_range"),
        sa.CheckConstraint("max_uses IS NULL OR max_uses > 0", name="max_uses_positive"),
    )
    op.create_index("idx_coupons_event", "coupons", ["event_id"])
    op.add_column(
        "registrations",
        sa.Column("coupon_id", sa.BigInteger(), sa.ForeignKey("coupons.id", ondelete="SET NULL")),
    )
    op.create_index("idx_registrations_coupon", "registrations", ["coupon_id"])


def downgrade() -> None:
    op.drop_index("idx_registrations_coupon", table_name="registrations")
    op.drop_column("registrations", "coupon_id")
    op.drop_table("coupons")
