from datetime import datetime, timedelta
from decimal import Decimal

from pydantic import BaseModel, Field, computed_field

from app.core.config import settings


class RegistrationRead(BaseModel):
    id: int
    ticket_id: int
    ticket_name: str
    event_id: int
    event_title: str
    event_starts_at: datetime
    created_at: datetime
    paid_at: datetime | None
    used_at: datetime | None
    price_paid: Decimal | None
    # só existe para ingresso pago (é o conteúdo do QR code)
    code: str | None = None
    pay_until: datetime | None = None  # prazo para pagar (só ingresso pago ainda pendente)
    needs_payment: bool = False
    coupon_code: str | None = None
    amount_due: Decimal | None = None  # valor a pagar já com o cupom (só pendentes)

    @computed_field
    @property
    def status(self) -> str:
        if self.used_at is not None:
            return "usado"
        if self.paid_at is not None:
            return "pago"
        return "pendente"

    @classmethod
    def build(cls, registration, ticket, event) -> "RegistrationRead":
        from app.services import coupons
        from app.services.tickets import price_of

        base_price = price_of(registration, ticket)
        return cls(
            id=registration.id,
            ticket_id=ticket.id,
            ticket_name=ticket.name,
            event_id=event.id,
            event_title=event.title,
            event_starts_at=event.starts_at,
            created_at=registration.created_at,
            paid_at=registration.paid_at,
            used_at=registration.used_at,
            price_paid=registration.price_paid,
            code=registration.code if registration.paid_at is not None else None,
            needs_payment=registration.paid_at is None and ticket.value > 0,
            coupon_code=registration.coupon.code if registration.coupon else None,
            amount_due=(
                (coupons.discounted(base_price, registration.coupon) if registration.coupon else base_price)
                if registration.paid_at is None and ticket.value > 0
                else None
            ),
            pay_until=(
                registration.created_at + timedelta(minutes=settings.payment_hold_minutes)
                if registration.paid_at is None and ticket.value > 0
                else None
            ),
        )


class TransferIn(BaseModel):
    to_email: str = Field(min_length=3, max_length=255)


class GroupRegistrationIn(BaseModel):
    """Compra em grupo: 1 vaga para cada e-mail (cada um já precisa ter conta no Sport Agora)."""

    emails: list[str] = Field(min_length=1, max_length=20)


class GroupRegistrationItem(BaseModel):
    email: str
    ok: bool
    reason: str | None = None
    registration_id: int | None = None


class PaymentCheckout(BaseModel):
    payment_id: int | None = None  # None: cupom de 100%, nada a pagar
    checkout_url: str | None = None
    paid: bool = False


class CheckInIn(BaseModel):
    code: str = Field(min_length=8, max_length=64)


class CheckInResult(BaseModel):
    attendee_name: str
    ticket_name: str
    used_at: datetime


class AttendeeRead(BaseModel):
    registration_id: int
    name: str
    ticket_name: str
    paid_at: datetime | None
    used_at: datetime | None
