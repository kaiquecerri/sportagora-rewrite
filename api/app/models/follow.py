from datetime import datetime

from sqlalchemy import (
    BigInteger,
    DateTime,
    ForeignKey,
    Identity,
    Index,
    UniqueConstraint,
    func,
)
from sqlalchemy.orm import Mapped, mapped_column

from app.db.base import Base


class Follow(Base):
    """Usuário seguindo um organizador: avisado quando ele publica um evento novo."""

    __tablename__ = "follows"
    __table_args__ = (
        UniqueConstraint("follower_id", "organizer_id", name="uq_follow_follower_organizer"),
        Index("idx_follows_follower", "follower_id", "id"),
        Index("idx_follows_organizer", "organizer_id"),
    )

    id: Mapped[int] = mapped_column(BigInteger, Identity(always=True), primary_key=True)
    follower_id: Mapped[int] = mapped_column(BigInteger, ForeignKey("users.id", ondelete="CASCADE"))
    organizer_id: Mapped[int] = mapped_column(BigInteger, ForeignKey("users.id", ondelete="CASCADE"))
    created_at: Mapped[datetime] = mapped_column(DateTime(timezone=True), server_default=func.now())
