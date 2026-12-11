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


class EventSponsor(Base):
    """Patrocinador exibido na página do evento."""

    __tablename__ = "event_sponsors"
    __table_args__ = (Index("idx_event_sponsors_event", "event_id"),)

    id: Mapped[int] = mapped_column(BigInteger, Identity(always=True), primary_key=True)
    event_id: Mapped[int] = mapped_column(BigInteger, ForeignKey("events.id", ondelete="CASCADE"))
    name: Mapped[str] = mapped_column(String(80))
    url: Mapped[str | None] = mapped_column(String(300))
    logo: Mapped[str] = mapped_column(String(255))
    created_at: Mapped[datetime] = mapped_column(DateTime(timezone=True), server_default=func.now())


class EventResult(Base):
    """Linha da classificação/resultado do evento, publicada pelo organizador."""

    __tablename__ = "event_results"
    __table_args__ = (Index("idx_event_results_event", "event_id", "position"),)

    id: Mapped[int] = mapped_column(BigInteger, Identity(always=True), primary_key=True)
    event_id: Mapped[int] = mapped_column(BigInteger, ForeignKey("events.id", ondelete="CASCADE"))
    position: Mapped[int] = mapped_column(SmallInteger)
    name: Mapped[str] = mapped_column(String(80))
    detail: Mapped[str | None] = mapped_column(String(80))  # tempo, pontos, placar...


class EventPhoto(Base):
    """Foto da galeria pós-evento, enviada por quem participou (check-in) ou pelo organizador."""

    __tablename__ = "event_photos"
    __table_args__ = (Index("idx_event_photos_event", "event_id", "id"),)

    id: Mapped[int] = mapped_column(BigInteger, Identity(always=True), primary_key=True)
    event_id: Mapped[int] = mapped_column(BigInteger, ForeignKey("events.id", ondelete="CASCADE"))
    user_id: Mapped[int] = mapped_column(BigInteger, ForeignKey("users.id", ondelete="CASCADE"))
    path: Mapped[str] = mapped_column(String(255))
    created_at: Mapped[datetime] = mapped_column(DateTime(timezone=True), server_default=func.now())
