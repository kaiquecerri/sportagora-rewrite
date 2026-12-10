"""notifications: tentativas de envio de e-mail com espera crescente

Revision ID: c3f6b8d02e57
Revises: b2e5a7c91d46
Create Date: 2026-12-21 10:00:00.000000

"""
from collections.abc import Sequence

import sqlalchemy as sa

from alembic import op

revision: str = "c3f6b8d02e57"
down_revision: str | Sequence[str] | None = "b2e5a7c91d46"
branch_labels: str | Sequence[str] | None = None
depends_on: str | Sequence[str] | None = None


def upgrade() -> None:
    op.add_column("notifications", sa.Column("email_attempts", sa.SmallInteger(), server_default="0", nullable=False))
    op.add_column("notifications", sa.Column("email_retry_at", sa.DateTime(timezone=True)))


def downgrade() -> None:
    op.drop_column("notifications", "email_retry_at")
    op.drop_column("notifications", "email_attempts")
