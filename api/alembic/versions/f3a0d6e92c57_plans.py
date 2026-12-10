"""organizer plans

Revision ID: f3a0d6e92c57
Revises: e29f5c8d1b46
Create Date: 2026-12-13 20:00:00.000000

"""
from collections.abc import Sequence

import sqlalchemy as sa

from alembic import op

revision: str = "f3a0d6e92c57"
down_revision: str | Sequence[str] | None = "e29f5c8d1b46"
branch_labels: str | Sequence[str] | None = None
depends_on: str | Sequence[str] | None = None


def upgrade() -> None:
    op.add_column("users", sa.Column("plan", sa.String(12), nullable=False, server_default="gratis"))
    op.add_column("users", sa.Column("plan_expires_at", sa.DateTime(timezone=True), nullable=True))
    op.create_check_constraint("ck_users_plan", "users", "plan IN ('gratis','organizador','pro')")
    # cobrança de plano (em vez de ingresso): registration_id fica nulo e `plan` diz o que foi comprado
    op.add_column("payments", sa.Column("plan", sa.String(12), nullable=True))


def downgrade() -> None:
    op.drop_column("payments", "plan")
    op.drop_constraint("ck_users_plan", "users", type_="check")
    op.drop_column("users", "plan_expires_at")
    op.drop_column("users", "plan")
