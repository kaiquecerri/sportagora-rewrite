"""add event banner

Revision ID: c41d7a9e2b10
Revises: aa98606735fb
Create Date: 2026-12-10 10:00:00.000000

"""
from collections.abc import Sequence

import sqlalchemy as sa

from alembic import op

# revision identifiers, used by Alembic.
revision: str = "c41d7a9e2b10"
down_revision: str | Sequence[str] | None = "aa98606735fb"
branch_labels: str | Sequence[str] | None = None
depends_on: str | Sequence[str] | None = None


def upgrade() -> None:
    op.add_column("events", sa.Column("banner", sa.String(length=255), nullable=True))


def downgrade() -> None:
    op.drop_column("events", "banner")
