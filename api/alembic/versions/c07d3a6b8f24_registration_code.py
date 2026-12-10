"""registration code (QR do ingresso)

Revision ID: c07d3a6b8f24
Revises: b96c2f5a7e13
Create Date: 2026-12-13 12:00:00.000000

"""
from collections.abc import Sequence

import sqlalchemy as sa

from alembic import op

revision: str = "c07d3a6b8f24"
down_revision: str | Sequence[str] | None = "b96c2f5a7e13"
branch_labels: str | Sequence[str] | None = None
depends_on: str | Sequence[str] | None = None

CODE = "replace(gen_random_uuid()::text, '-', '')"


def upgrade() -> None:
    # código secreto e imprevisível (122 bits) que vai no QR; as inscrições antigas recebem um também
    op.add_column("registrations", sa.Column("code", sa.String(length=32), nullable=True, server_default=sa.text(CODE)))
    op.execute(f"UPDATE registrations SET code = {CODE} WHERE code IS NULL")
    op.alter_column("registrations", "code", nullable=False)
    op.create_unique_constraint("uq_registrations_code", "registrations", ["code"])


def downgrade() -> None:
    op.drop_constraint("uq_registrations_code", "registrations", type_="unique")
    op.drop_column("registrations", "code")
