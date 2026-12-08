"""seed sports

Revision ID: aa98606735fb
Revises: 8e2e88a91459
Create Date: 2026-12-08 15:15:06.414819

"""
from typing import Sequence, Union

from alembic import op
import sqlalchemy as sa


# revision identifiers, used by Alembic.
revision: str = 'aa98606735fb'
down_revision: Union[str, Sequence[str], None] = '8e2e88a91459'
branch_labels: Union[str, Sequence[str], None] = None
depends_on: Union[str, Sequence[str], None] = None


SPORTS = [
    "Futebol",
    "Futsal",
    "Vôlei",
    "Basquete",
    "Handebol",
    "Tênis",
    "Natação",
    "Corrida",
    "Ciclismo",
    "Skate",
]

sports_table = sa.table("sports", sa.column("name", sa.String))


def upgrade() -> None:
    """Insere os esportes iniciais."""
    op.bulk_insert(sports_table, [{"name": name} for name in SPORTS])


def downgrade() -> None:
    """Remove apenas os esportes inseridos por esta migration."""
    op.execute(
        sports_table.delete().where(sports_table.c.name.in_(SPORTS))
    )
