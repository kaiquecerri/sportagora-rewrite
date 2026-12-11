"""patrocinadores, resultados e galeria do evento

Revision ID: d26a7b54c1e0
Revises: c15f6a43b0d9
Create Date: 2026-12-11 13:00:00.000000

"""
from collections.abc import Sequence

import sqlalchemy as sa
from alembic import op

revision: str = "d26a7b54c1e0"
down_revision: str | Sequence[str] | None = "c15f6a43b0d9"
branch_labels: str | Sequence[str] | None = None
depends_on: str | Sequence[str] | None = None


def _event_fk() -> sa.Column:
    return sa.Column("event_id", sa.BigInteger(), sa.ForeignKey("events.id", ondelete="CASCADE"), nullable=False)


def upgrade() -> None:
    op.create_table(
        "event_sponsors",
        sa.Column("id", sa.BigInteger(), sa.Identity(always=True), primary_key=True),
        _event_fk(),
        sa.Column("name", sa.String(80), nullable=False),
        sa.Column("url", sa.String(300), nullable=True),
        sa.Column("logo", sa.String(255), nullable=False),
        sa.Column("created_at", sa.DateTime(timezone=True), server_default=sa.func.now(), nullable=False),
    )
    op.create_index("idx_event_sponsors_event", "event_sponsors", ["event_id"])
    op.create_table(
        "event_results",
        sa.Column("id", sa.BigInteger(), sa.Identity(always=True), primary_key=True),
        _event_fk(),
        sa.Column("position", sa.SmallInteger(), nullable=False),
        sa.Column("name", sa.String(80), nullable=False),
        sa.Column("detail", sa.String(80), nullable=True),
    )
    op.create_index("idx_event_results_event", "event_results", ["event_id", "position"])
    op.create_table(
        "event_photos",
        sa.Column("id", sa.BigInteger(), sa.Identity(always=True), primary_key=True),
        _event_fk(),
        sa.Column("user_id", sa.BigInteger(), sa.ForeignKey("users.id", ondelete="CASCADE"), nullable=False),
        sa.Column("path", sa.String(255), nullable=False),
        sa.Column("created_at", sa.DateTime(timezone=True), server_default=sa.func.now(), nullable=False),
    )
    op.create_index("idx_event_photos_event", "event_photos", ["event_id", "id"])


def downgrade() -> None:
    op.drop_table("event_photos")
    op.drop_table("event_results")
    op.drop_table("event_sponsors")
