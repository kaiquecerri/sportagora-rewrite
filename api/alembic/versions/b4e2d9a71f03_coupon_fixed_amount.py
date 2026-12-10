"""coupon: fixed amount discount + per-user usage limit

Revision ID: b4e2d9a71f03
Revises: a7c1f49e6d82
Create Date: 2026-12-10 21:00:00.000000

"""
from collections.abc import Sequence

import sqlalchemy as sa
from alembic import op

revision: str = "b4e2d9a71f03"
down_revision: str | Sequence[str] | None = "a7c1f49e6d82"
branch_labels: str | Sequence[str] | None = None
depends_on: str | Sequence[str] | None = None


def upgrade() -> None:
    op.alter_column("coupons", "percent", nullable=True)
    op.add_column("coupons", sa.Column("amount_off", sa.Numeric(10, 2), nullable=True))
    op.add_column("coupons", sa.Column("max_uses_per_user", sa.Integer(), nullable=True))
    op.execute(
        "ALTER TABLE coupons ADD CONSTRAINT percent_or_amount_off "
        "CHECK ((percent IS NOT NULL) <> (amount_off IS NOT NULL))"
    )
    op.execute("ALTER TABLE coupons ADD CONSTRAINT amount_off_positive CHECK (amount_off IS NULL OR amount_off > 0)")
    op.execute(
        "ALTER TABLE coupons ADD CONSTRAINT max_uses_per_user_positive "
        "CHECK (max_uses_per_user IS NULL OR max_uses_per_user > 0)"
    )


def downgrade() -> None:
    op.execute("ALTER TABLE coupons DROP CONSTRAINT max_uses_per_user_positive")
    op.execute("ALTER TABLE coupons DROP CONSTRAINT amount_off_positive")
    op.execute("ALTER TABLE coupons DROP CONSTRAINT percent_or_amount_off")
    op.drop_column("coupons", "max_uses_per_user")
    op.drop_column("coupons", "amount_off")
    op.alter_column("coupons", "percent", nullable=False)
