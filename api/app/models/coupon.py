from datetime import datetime
from decimal import Decimal

from sqlalchemy import (
    BigInteger,
    Boolean,
    CheckConstraint,
    DateTime,
    ForeignKey,
    Identity,
    Index,
    Integer,
    Numeric,
    SmallInteger,
    String,
    UniqueConstraint,
    func,
    true,
)
from sqlalchemy.orm import Mapped, mapped_column

from app.db.base import Base


class Coupon(Base):
    """Cupom de desconto de um evento, criado pelo organizador: percentual OU valor fixo em R$
    (nunca os dois)."""

    __tablename__ = "coupons"
    __table_args__ = (
        UniqueConstraint("event_id", "code", name="uq_coupon_event_code"),
        CheckConstraint("percent BETWEEN 1 AND 100", name="percent_range"),
        CheckConstraint("max_uses IS NULL OR max_uses > 0", name="max_uses_positive"),
        CheckConstraint("max_uses_per_user IS NULL OR max_uses_per_user > 0", name="max_uses_per_user_positive"),
        CheckConstraint("amount_off IS NULL OR amount_off > 0", name="amount_off_positive"),
        CheckConstraint("(percent IS NOT NULL) <> (amount_off IS NOT NULL)", name="percent_or_amount_off"),
        Index("idx_coupons_event", "event_id"),
    )

    id: Mapped[int] = mapped_column(BigInteger, Identity(always=True), primary_key=True)
    event_id: Mapped[int] = mapped_column(BigInteger, ForeignKey("events.id", ondelete="CASCADE"))
    code: Mapped[str] = mapped_column(String(20))
    percent: Mapped[int | None] = mapped_column(SmallInteger)
    amount_off: Mapped[Decimal | None] = mapped_column(Numeric(10, 2))
    max_uses: Mapped[int | None] = mapped_column(Integer)
    max_uses_per_user: Mapped[int | None] = mapped_column(Integer)
    expires_at: Mapped[datetime | None] = mapped_column(DateTime(timezone=True))
    active: Mapped[bool] = mapped_column(Boolean, server_default=true())
    created_at: Mapped[datetime] = mapped_column(DateTime(timezone=True), server_default=func.now())
