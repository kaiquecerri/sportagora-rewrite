"""indicacao com recompensa

Revision ID: a93d4f21e8b7
Revises: f17c3b8e9d42
Create Date: 2026-12-10 23:40:00.000000

"""
from collections.abc import Sequence

import sqlalchemy as sa
from alembic import op

revision: str = "a93d4f21e8b7"
down_revision: str | Sequence[str] | None = "f17c3b8e9d42"
branch_labels: str | Sequence[str] | None = None
depends_on: str | Sequence[str] | None = None


def upgrade() -> None:
    op.create_table(
        "referrals",
        sa.Column("id", sa.BigInteger(), sa.Identity(always=True), primary_key=True),
        sa.Column("referrer_id", sa.BigInteger(), sa.ForeignKey("users.id", ondelete="CASCADE"), nullable=False),
        sa.Column("referred_id", sa.BigInteger(), sa.ForeignKey("users.id", ondelete="CASCADE"), nullable=False),
        sa.Column("rewarded", sa.Boolean(), server_default=sa.false(), nullable=False),
        sa.Column("created_at", sa.DateTime(timezone=True), server_default=sa.func.now(), nullable=False),
        sa.UniqueConstraint("referred_id", name="uq_referral_referred"),
        sa.CheckConstraint("referrer_id <> referred_id", name="referral_not_self"),
    )
    op.create_table(
        "referral_credits",
        sa.Column("id", sa.BigInteger(), sa.Identity(always=True), primary_key=True),
        sa.Column("user_id", sa.BigInteger(), sa.ForeignKey("users.id", ondelete="CASCADE"), nullable=False),
        sa.Column("amount", sa.Numeric(10, 2), nullable=False),
        sa.Column("consumed", sa.Boolean(), server_default=sa.false(), nullable=False),
        sa.Column("created_at", sa.DateTime(timezone=True), server_default=sa.func.now(), nullable=False),
        sa.CheckConstraint("amount > 0", name="referral_credit_amount_positive"),
    )
    op.add_column(
        "registrations",
        sa.Column("referral_credit_id", sa.BigInteger(), sa.ForeignKey("referral_credits.id", ondelete="SET NULL"), nullable=True),
    )


def downgrade() -> None:
    op.drop_column("registrations", "referral_credit_id")
    op.drop_table("referral_credits")
    op.drop_table("referrals")
