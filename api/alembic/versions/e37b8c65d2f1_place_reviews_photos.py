"""avaliacoes e fotos de locais

Revision ID: e37b8c65d2f1
Revises: d26a7b54c1e0
Create Date: 2026-12-11 14:00:00.000000

"""
from collections.abc import Sequence

import sqlalchemy as sa
from alembic import op

revision: str = "e37b8c65d2f1"
down_revision: str | Sequence[str] | None = "d26a7b54c1e0"
branch_labels: str | Sequence[str] | None = None
depends_on: str | Sequence[str] | None = None


def _fks() -> list[sa.Column]:
    return [
        sa.Column("place_id", sa.BigInteger(), sa.ForeignKey("places.id", ondelete="CASCADE"), nullable=False),
        sa.Column("user_id", sa.BigInteger(), sa.ForeignKey("users.id", ondelete="CASCADE"), nullable=False),
    ]


def upgrade() -> None:
    op.create_table(
        "place_reviews",
        sa.Column("id", sa.BigInteger(), sa.Identity(always=True), primary_key=True),
        *_fks(),
        sa.Column("rating", sa.SmallInteger(), nullable=False),
        sa.Column("comment", sa.String(500), nullable=True),
        sa.Column("created_at", sa.DateTime(timezone=True), server_default=sa.func.now(), nullable=False),
        sa.UniqueConstraint("place_id", "user_id", name="uq_place_review_user"),
        sa.CheckConstraint("rating BETWEEN 1 AND 5", name="place_rating_range"),
    )
    op.create_index("idx_place_reviews_place", "place_reviews", ["place_id", "id"])
    op.create_table(
        "place_photos",
        sa.Column("id", sa.BigInteger(), sa.Identity(always=True), primary_key=True),
        *_fks(),
        sa.Column("path", sa.String(255), nullable=False),
        sa.Column("created_at", sa.DateTime(timezone=True), server_default=sa.func.now(), nullable=False),
    )
    op.create_index("idx_place_photos_place", "place_photos", ["place_id", "id"])


def downgrade() -> None:
    op.drop_table("place_photos")
    op.drop_table("place_reviews")
