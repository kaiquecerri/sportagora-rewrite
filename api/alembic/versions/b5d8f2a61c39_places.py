"""places (Pratique: mapa de locais esportivos)

Revision ID: b5d8f2a61c39
Revises: a4c7e1d95b28
Create Date: 2026-12-14 10:00:00.000000

"""
from collections.abc import Sequence

import sqlalchemy as sa

from alembic import op

revision: str = "b5d8f2a61c39"
down_revision: str | Sequence[str] | None = "a4c7e1d95b28"
branch_labels: str | Sequence[str] | None = None
depends_on: str | Sequence[str] | None = None


def upgrade() -> None:
    op.create_table(
        "places",
        sa.Column("id", sa.BigInteger(), sa.Identity(always=True), primary_key=True),
        sa.Column("name", sa.String(80), nullable=False),
        sa.Column("address", sa.String(200), nullable=False),
        sa.Column("city", sa.String(80), nullable=False),
        sa.Column("uf", sa.String(2), nullable=False),
        sa.Column("lat", sa.Float(), nullable=False),
        sa.Column("lng", sa.Float(), nullable=False),
        sa.Column("description", sa.String(500)),
        sa.Column("status", sa.String(10), nullable=False, server_default="pendente"),
        sa.Column("submitted_by", sa.BigInteger(), sa.ForeignKey("users.id", ondelete="SET NULL")),
        sa.Column("created_at", sa.DateTime(timezone=True), server_default=sa.func.now(), nullable=False),
        sa.CheckConstraint("status IN ('pendente','aprovado','recusado')", name="ck_places_status"),
        sa.CheckConstraint("lat BETWEEN -90 AND 90 AND lng BETWEEN -180 AND 180", name="ck_places_coords"),
    )
    op.create_index("idx_places_status_uf", "places", ["status", "uf"])
    op.create_table(
        "place_sports",
        sa.Column("place_id", sa.BigInteger(), sa.ForeignKey("places.id", ondelete="CASCADE"), primary_key=True),
        sa.Column("sport_id", sa.BigInteger(), sa.ForeignKey("sports.id", ondelete="CASCADE"), primary_key=True),
    )
    op.create_index("idx_place_sports_sport", "place_sports", ["sport_id"])


def downgrade() -> None:
    op.drop_table("place_sports")
    op.drop_table("places")
