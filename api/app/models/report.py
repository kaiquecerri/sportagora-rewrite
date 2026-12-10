from datetime import datetime

from sqlalchemy import (
    BigInteger,
    CheckConstraint,
    DateTime,
    ForeignKey,
    Identity,
    Index,
    String,
    UniqueConstraint,
    func,
)
from sqlalchemy.orm import Mapped, mapped_column

from app.db.base import Base

REASONS = ("enganoso", "ilegal", "ofensivo", "spam", "outro")
OPEN, RESOLVED, DISMISSED = "aberta", "resolvida", "descartada"


class EventReport(Base):
    """Denúncia de um evento feita por um usuário (uma por pessoa por evento)."""

    __tablename__ = "event_reports"
    __table_args__ = (
        CheckConstraint("reason IN ('enganoso','ilegal','ofensivo','spam','outro')", name="ck_reports_reason"),
        CheckConstraint("status IN ('aberta','resolvida','descartada')", name="ck_reports_status"),
        UniqueConstraint("event_id", "reporter_id", name="uq_reports_event_reporter"),
        Index("idx_reports_status_created", "status", "created_at"),
    )

    id: Mapped[int] = mapped_column(BigInteger, Identity(always=True), primary_key=True)
    event_id: Mapped[int] = mapped_column(BigInteger, ForeignKey("events.id", ondelete="CASCADE"))
    reporter_id: Mapped[int] = mapped_column(BigInteger, ForeignKey("users.id", ondelete="CASCADE"))
    reason: Mapped[str] = mapped_column(String(12))
    details: Mapped[str | None] = mapped_column(String(500))
    status: Mapped[str] = mapped_column(String(10), server_default=OPEN)
    created_at: Mapped[datetime] = mapped_column(DateTime(timezone=True), server_default=func.now())
    resolved_at: Mapped[datetime | None] = mapped_column(DateTime(timezone=True))
    resolved_by: Mapped[int | None] = mapped_column(BigInteger, ForeignKey("users.id", ondelete="SET NULL"))
