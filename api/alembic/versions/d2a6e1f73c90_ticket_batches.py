"""preço por lote dos ingressos

Revision ID: d2a6e1f73c90
Revises: c91f4a2e8d56
Create Date: 2026-12-10 22:10:00.000000

"""
from collections.abc import Sequence

import sqlalchemy as sa
from alembic import op

revision: str = "d2a6e1f73c90"
down_revision: str | Sequence[str] | None = "c91f4a2e8d56"
branch_labels: str | Sequence[str] | None = None
depends_on: str | Sequence[str] | None = None


def upgrade() -> None:
    op.create_table(
        "ticket_batches",
        sa.Column("id", sa.BigInteger(), sa.Identity(always=True), primary_key=True),
        sa.Column("ticket_id", sa.BigInteger(), sa.ForeignKey("tickets.id", ondelete="CASCADE"), nullable=False),
        sa.Column("position", sa.SmallInteger(), nullable=False),
        sa.Column("quantity", sa.Integer(), nullable=False),
        sa.Column("value", sa.Numeric(10, 2), nullable=False),
        sa.CheckConstraint("quantity > 0", name="quantity_positive"),
        sa.CheckConstraint("value > 0", name="value_positive"),
        sa.UniqueConstraint("ticket_id", "position", name="uq_ticket_batches_position"),
    )
    op.create_index("idx_ticket_batches_ticket", "ticket_batches", ["ticket_id"])
    op.add_column("registrations", sa.Column("unit_price", sa.Numeric(10, 2), nullable=True))
    op.create_check_constraint("unit_price_non_negative", "registrations", "unit_price >= 0")


def downgrade() -> None:
    op.drop_constraint("unit_price_non_negative", "registrations", type_="check")
    op.drop_column("registrations", "unit_price")
    op.drop_index("idx_ticket_batches_ticket", table_name="ticket_batches")
    op.drop_table("ticket_batches")
