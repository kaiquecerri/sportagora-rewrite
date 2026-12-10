"""event max duration (30 days) — keeps the "upcoming events" listing query fast as the
catalog grows: see upcoming_floor() in app/services/events.py

Revision ID: a7c1f49e6d82
Revises: e63f9c2d4b88
Create Date: 2026-12-10 20:40:00.000000

"""
from collections.abc import Sequence

from alembic import op

revision: str = "a7c1f49e6d82"
down_revision: str | Sequence[str] | None = "c3f6b8d02e57"
branch_labels: str | Sequence[str] | None = None
depends_on: str | Sequence[str] | None = None


def upgrade() -> None:
    op.execute("ALTER TABLE events ADD CONSTRAINT max_duration CHECK (ends_at - starts_at <= interval '30 days')")


def downgrade() -> None:
    op.execute("ALTER TABLE events DROP CONSTRAINT max_duration")
