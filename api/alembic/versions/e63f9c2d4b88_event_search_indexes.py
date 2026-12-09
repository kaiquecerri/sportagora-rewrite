"""event listing and search indexes

Revision ID: e63f9c2d4b88
Revises: d52e8b1f3a77
Create Date: 2026-12-11 10:00:00.000000

"""
from collections.abc import Sequence

from alembic import op

revision: str = "e63f9c2d4b88"
down_revision: str | Sequence[str] | None = "d52e8b1f3a77"
branch_labels: str | Sequence[str] | None = None
depends_on: str | Sequence[str] | None = None


def upgrade() -> None:
    # busca por trecho do título (ILIKE '%texto%') sem varrer a tabela inteira
    op.execute("CREATE EXTENSION IF NOT EXISTS pg_trgm")
    op.execute("CREATE INDEX idx_events_title_trgm ON events USING gin (title gin_trgm_ops)")
    # listagem pública: só eventos ativos, na ordem da tela; ends_at vai dentro do índice para
    # descartar os eventos já encerrados sem precisar ler a tabela
    op.execute(
        "CREATE INDEX idx_events_upcoming ON events (starts_at, id) INCLUDE (ends_at) WHERE active"
    )


def downgrade() -> None:
    op.execute("DROP INDEX idx_events_upcoming")
    op.execute("DROP INDEX idx_events_title_trgm")
    # a extensão fica instalada: pode estar em uso por outros índices
