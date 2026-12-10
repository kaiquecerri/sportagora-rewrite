"""payments

Revision ID: d18e4b7c9a35
Revises: c07d3a6b8f24
Create Date: 2026-12-13 15:00:00.000000

"""
from collections.abc import Sequence

import sqlalchemy as sa

from alembic import op

revision: str = "d18e4b7c9a35"
down_revision: str | Sequence[str] | None = "c07d3a6b8f24"
branch_labels: str | Sequence[str] | None = None
depends_on: str | Sequence[str] | None = None


def upgrade() -> None:
    op.create_table(
        "payments",
        sa.Column("id", sa.BigInteger(), sa.Identity(always=True), primary_key=True),
        sa.Column("registration_id", sa.BigInteger(), sa.ForeignKey("registrations.id", ondelete="SET NULL")),
        sa.Column("user_id", sa.BigInteger(), sa.ForeignKey("users.id", ondelete="RESTRICT"), nullable=False),
        sa.Column("amount", sa.Numeric(10, 2), nullable=False),
        sa.Column("provider", sa.String(20), nullable=False),
        sa.Column("provider_ref", sa.String(100)),
        sa.Column("provider_payment_id", sa.String(40)),
        sa.Column("status", sa.String(12), nullable=False, server_default="pendente"),
        sa.Column("checkout_url", sa.Text()),
        sa.Column("created_at", sa.DateTime(timezone=True), server_default=sa.func.now(), nullable=False),
        sa.Column("paid_at", sa.DateTime(timezone=True)),
        sa.Column("refunded_at", sa.DateTime(timezone=True)),
        sa.CheckConstraint("amount > 0", name="ck_payments_amount_positive"),
        sa.CheckConstraint("status IN ('pendente','pago','estornado','falhou')", name="ck_payments_status"),
    )
    op.create_index("idx_payments_registration", "payments", ["registration_id"])
    op.create_index("idx_payments_user", "payments", ["user_id"])
    op.create_index("idx_payments_provider_payment", "payments", ["provider", "provider_payment_id"])


def downgrade() -> None:
    op.drop_table("payments")
