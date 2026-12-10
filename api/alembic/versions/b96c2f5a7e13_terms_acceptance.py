"""terms acceptance on users

Revision ID: b96c2f5a7e13
Revises: a85b1e4f6d02
Create Date: 2026-12-13 10:00:00.000000

"""
from collections.abc import Sequence

import sqlalchemy as sa

from alembic import op

revision: str = "b96c2f5a7e13"
down_revision: str | Sequence[str] | None = "a85b1e4f6d02"
branch_labels: str | Sequence[str] | None = None
depends_on: str | Sequence[str] | None = None


def upgrade() -> None:
    # quando e qual versão dos Termos/Política a pessoa aceitou (prova do consentimento, LGPD)
    op.add_column("users", sa.Column("terms_accepted_at", sa.DateTime(timezone=True), nullable=True))
    op.add_column("users", sa.Column("terms_version", sa.String(length=10), nullable=True))


def downgrade() -> None:
    op.drop_column("users", "terms_version")
    op.drop_column("users", "terms_accepted_at")
