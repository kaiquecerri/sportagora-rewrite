"""address city expression index and events.address_id index

Revision ID: f74a0d3e5c99
Revises: e63f9c2d4b88
Create Date: 2026-12-11 11:00:00.000000

"""
from collections.abc import Sequence

from alembic import op

revision: str = "f74a0d3e5c99"
down_revision: str | Sequence[str] | None = "e63f9c2d4b88"
branch_labels: str | Sequence[str] | None = None
depends_on: str | Sequence[str] | None = None


def upgrade() -> None:
    # o filtro da listagem compara lower(city): sem este índice ele varre a tabela de endereços
    op.execute("CREATE INDEX idx_address_uf_lower_city ON address (uf, lower(city))")
    # chave estrangeira sem índice: o planner precisa dele para ir do endereço ao evento
    op.execute("CREATE INDEX idx_events_address_id ON events (address_id)")


def downgrade() -> None:
    op.execute("DROP INDEX idx_events_address_id")
    op.execute("DROP INDEX idx_address_uf_lower_city")
