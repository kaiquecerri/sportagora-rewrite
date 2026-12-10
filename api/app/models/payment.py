from datetime import datetime
from decimal import Decimal

from sqlalchemy import (
    BigInteger,
    CheckConstraint,
    DateTime,
    ForeignKey,
    Identity,
    Index,
    Numeric,
    String,
    Text,
    func,
)
from sqlalchemy.orm import Mapped, mapped_column

from app.db.base import Base

PENDING, PAID, REFUNDED, FAILED = "pendente", "pago", "estornado", "falhou"


class Payment(Base):
    """Uma cobrança de ingresso no provedor de pagamento (histórico que sobrevive ao estorno)."""

    __tablename__ = "payments"
    __table_args__ = (
        CheckConstraint("amount > 0", name="ck_payments_amount_positive"),
        CheckConstraint("status IN ('pendente','pago','estornado','falhou')", name="ck_payments_status"),
        Index("idx_payments_registration", "registration_id"),
        Index("idx_payments_user", "user_id"),
        Index("idx_payments_provider_payment", "provider", "provider_payment_id"),
    )

    id: Mapped[int] = mapped_column(BigInteger, Identity(always=True), primary_key=True)
    registration_id: Mapped[int | None] = mapped_column(
        BigInteger, ForeignKey("registrations.id", ondelete="SET NULL")
    )
    user_id: Mapped[int] = mapped_column(BigInteger, ForeignKey("users.id", ondelete="RESTRICT"))
    amount: Mapped[Decimal] = mapped_column(Numeric(10, 2))
    provider: Mapped[str] = mapped_column(String(20))
    provider_ref: Mapped[str | None] = mapped_column(String(100))
    provider_payment_id: Mapped[str | None] = mapped_column(String(40))
    plan: Mapped[str | None] = mapped_column(String(12))  # preenchido quando a cobrança é de um plano
    status: Mapped[str] = mapped_column(String(12), server_default=PENDING)
    checkout_url: Mapped[str | None] = mapped_column(Text)
    created_at: Mapped[datetime] = mapped_column(DateTime(timezone=True), server_default=func.now())
    paid_at: Mapped[datetime | None] = mapped_column(DateTime(timezone=True))
    refunded_at: Mapped[datetime | None] = mapped_column(DateTime(timezone=True))
