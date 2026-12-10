from datetime import datetime

from sqlalchemy import (
    BigInteger,
    DateTime,
    ForeignKey,
    Identity,
    Index,
    SmallInteger,
    String,
    func,
)
from sqlalchemy.orm import Mapped, mapped_column

from app.db.base import Base


class SavedSearch(Base):
    """Filtro de busca salvo: avisa o usuário quando um evento novo bate com ele."""

    __tablename__ = "saved_searches"
    __table_args__ = (Index("idx_saved_searches_user", "user_id", "id"),)

    id: Mapped[int] = mapped_column(BigInteger, Identity(always=True), primary_key=True)
    user_id: Mapped[int] = mapped_column(BigInteger, ForeignKey("users.id", ondelete="CASCADE"))
    sport_id: Mapped[int | None] = mapped_column(SmallInteger, ForeignKey("sports.id", ondelete="SET NULL"))
    uf: Mapped[str | None] = mapped_column(String(2))
    city: Mapped[str | None] = mapped_column(String(60))
    q: Mapped[str | None] = mapped_column(String(100))
    created_at: Mapped[datetime] = mapped_column(DateTime(timezone=True), server_default=func.now())
