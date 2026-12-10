"""waitlist: claim deadline for free-ticket offers

Revision ID: c91f4a2e8d56
Revises: b4e2d9a71f03
Create Date: 2026-12-10 21:30:00.000000

"""
from collections.abc import Sequence

import sqlalchemy as sa
from alembic import op

revision: str = "c91f4a2e8d56"
down_revision: str | Sequence[str] | None = "b4e2d9a71f03"
branch_labels: str | Sequence[str] | None = None
depends_on: str | Sequence[str] | None = None


def upgrade() -> None:
    op.add_column("waitlist_entries", sa.Column("offered_at", sa.DateTime(timezone=True), nullable=True))
    op.add_column("waitlist_entries", sa.Column("claim_deadline", sa.DateTime(timezone=True), nullable=True))


def downgrade() -> None:
    op.drop_column("waitlist_entries", "claim_deadline")
    op.drop_column("waitlist_entries", "offered_at")
