from datetime import datetime
from decimal import Decimal
from typing import TYPE_CHECKING

from sqlalchemy import (
    BigInteger,
    CheckConstraint,
    DateTime,
    ForeignKey,
    Identity,
    Index,
    Numeric,
    String,
    func,
    text,
)
from sqlalchemy.orm import Mapped, mapped_column, relationship

from app.db.base import Base

if TYPE_CHECKING:
    from app.models.coupon import Coupon


class Registration(Base):
    __tablename__ = "registrations"
    __table_args__ = (
        CheckConstraint("price_paid >= 0", name="price_paid_non_negative"),
        CheckConstraint("unit_price >= 0", name="unit_price_non_negative"),
        Index("idx_registrations_user", "user_id"),
        Index("idx_registrations_ticket", "ticket_id"),
    )

    id: Mapped[int] = mapped_column(
        BigInteger, Identity(always=True), primary_key=True
    )
    user_id: Mapped[int] = mapped_column(
        BigInteger, ForeignKey("users.id", ondelete="RESTRICT")
    )
    ticket_id: Mapped[int] = mapped_column(
        BigInteger, ForeignKey("tickets.id", ondelete="RESTRICT")
    )
    # segredo do QR code; só o dono do ingresso e a portaria do evento o conhecem
    code: Mapped[str] = mapped_column(
        String(32), unique=True, server_default=text("replace(gen_random_uuid()::text, '-', '')")
    )
    created_at: Mapped[datetime] = mapped_column(
        DateTime(timezone=True), server_default=func.now()
    )
    paid_at: Mapped[datetime | None] = mapped_column(DateTime(timezone=True))
    used_at: Mapped[datetime | None] = mapped_column(DateTime(timezone=True))
    reminded_at: Mapped[datetime | None] = mapped_column(DateTime(timezone=True))
    price_paid: Mapped[Decimal | None] = mapped_column(Numeric(10, 2))
    # preço do lote vigente no momento da inscrição (só ingresso com preço por lote; None = usa
    # o valor do ingresso direto). Travado aqui para não mudar se outros lotes venderem depois.
    unit_price: Mapped[Decimal | None] = mapped_column(Numeric(10, 2))
    coupon_id: Mapped[int | None] = mapped_column(BigInteger, ForeignKey("coupons.id", ondelete="SET NULL"))
    referral_credit_id: Mapped[int | None] = mapped_column(
        BigInteger, ForeignKey("referral_credits.id", ondelete="SET NULL")
    )

    coupon: Mapped["Coupon | None"] = relationship(lazy="selectin")
