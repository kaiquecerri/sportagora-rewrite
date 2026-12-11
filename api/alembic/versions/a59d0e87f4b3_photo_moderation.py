"""moderacao de fotos: status, denuncias

Revision ID: a59d0e87f4b3
Revises: f48c9d76e3a2
Create Date: 2026-12-11 17:00:00.000000

"""
from collections.abc import Sequence

import sqlalchemy as sa
from alembic import op

revision: str = "a59d0e87f4b3"
down_revision: str | Sequence[str] | None = "f48c9d76e3a2"
branch_labels: str | Sequence[str] | None = None
depends_on: str | Sequence[str] | None = None


def upgrade() -> None:
    for table in ("event_photos", "place_photos"):
        op.add_column(table, sa.Column("status", sa.String(10), server_default="aprovada", nullable=False))
        op.add_column(table, sa.Column("flagged", sa.Boolean(), server_default=sa.false(), nullable=False))
        op.create_check_constraint(f"ck_{table}_status", table, "status IN ('pendente','aprovada','recusada')")
    op.create_table(
        "photo_reports",
        sa.Column("id", sa.BigInteger(), sa.Identity(always=True), primary_key=True),
        sa.Column("kind", sa.String(10), nullable=False),
        sa.Column("photo_id", sa.BigInteger(), nullable=False),
        sa.Column("reporter_id", sa.BigInteger(), sa.ForeignKey("users.id", ondelete="CASCADE"), nullable=False),
        sa.Column("created_at", sa.DateTime(timezone=True), server_default=sa.func.now(), nullable=False),
        sa.UniqueConstraint("kind", "photo_id", "reporter_id", name="uq_photo_report"),
        sa.CheckConstraint("kind IN ('event','place')", name="ck_photo_reports_kind"),
    )


def downgrade() -> None:
    op.drop_table("photo_reports")
    for table in ("event_photos", "place_photos"):
        op.drop_constraint(f"ck_{table}_status", table)
        op.drop_column(table, "flagged")
        op.drop_column(table, "status")
