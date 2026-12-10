from datetime import datetime

from sqlalchemy import (
    BigInteger,
    CheckConstraint,
    DateTime,
    Float,
    ForeignKey,
    Identity,
    Index,
    String,
    func,
)
from sqlalchemy.orm import Mapped, mapped_column

from app.db.base import Base

PENDING, APPROVED, REJECTED = "pendente", "aprovado", "recusado"


class Place(Base):
    """Local para praticar esporte (quadra, parque, pista...). Sugestões entram como `pendente`."""

    __tablename__ = "places"
    __table_args__ = (
        CheckConstraint("status IN ('pendente','aprovado','recusado')", name="ck_places_status"),
        CheckConstraint("lat BETWEEN -90 AND 90 AND lng BETWEEN -180 AND 180", name="ck_places_coords"),
        Index("idx_places_status_uf", "status", "uf"),
    )

    id: Mapped[int] = mapped_column(BigInteger, Identity(always=True), primary_key=True)
    name: Mapped[str] = mapped_column(String(80))
    address: Mapped[str] = mapped_column(String(200))
    city: Mapped[str] = mapped_column(String(80))
    uf: Mapped[str] = mapped_column(String(2))
    lat: Mapped[float] = mapped_column(Float)
    lng: Mapped[float] = mapped_column(Float)
    description: Mapped[str | None] = mapped_column(String(500))
    status: Mapped[str] = mapped_column(String(10), server_default=PENDING)
    submitted_by: Mapped[int | None] = mapped_column(BigInteger, ForeignKey("users.id", ondelete="SET NULL"))
    created_at: Mapped[datetime] = mapped_column(DateTime(timezone=True), server_default=func.now())


class PlaceSport(Base):
    __tablename__ = "place_sports"

    place_id: Mapped[int] = mapped_column(BigInteger, ForeignKey("places.id", ondelete="CASCADE"), primary_key=True)
    sport_id: Mapped[int] = mapped_column(BigInteger, ForeignKey("sports.id", ondelete="CASCADE"), primary_key=True)
