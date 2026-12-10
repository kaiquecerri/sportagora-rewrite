"""Cupons de desconto: o organizador cria; o participante aplica na inscrição pendente antes de pagar."""
from datetime import UTC, datetime
from decimal import ROUND_HALF_UP, Decimal

from sqlalchemy import func, select
from sqlalchemy.exc import IntegrityError
from sqlalchemy.orm import Session

from app.core.exceptions import (
    CouponExistsError,
    CouponNotFoundError,
    EventNotFoundError,
    InvalidCouponError,
)
from app.models import Coupon, Event, Registration, User
from app.models.payment import FAILED, PENDING, Payment
from app.schemas.coupon import CouponCreate, CouponQuote, CouponRead
from app.services import payments
from app.services.events import check_can_manage


def discounted(value: Decimal, coupon: Coupon) -> Decimal:
    """Preço final com o cupom aplicado: percentual OU valor fixo (nunca abaixo de zero)."""
    value = Decimal(value)
    if coupon.percent is not None:
        final = value * (100 - coupon.percent) / 100
    else:
        final = max(value - coupon.amount_off, Decimal(0))
    return final.quantize(Decimal("0.01"), rounding=ROUND_HALF_UP)


def _used(db: Session, coupon_id: int, except_registration: int | None = None) -> int:
    q = select(func.count()).select_from(Registration).where(Registration.coupon_id == coupon_id)
    if except_registration is not None:
        q = q.where(Registration.id != except_registration)
    return db.scalar(q)


def _used_by_user(db: Session, coupon_id: int, user_id: int, except_registration: int | None = None) -> int:
    q = select(func.count()).select_from(Registration).where(
        Registration.coupon_id == coupon_id, Registration.user_id == user_id
    )
    if except_registration is not None:
        q = q.where(Registration.id != except_registration)
    return db.scalar(q)


def _read(db: Session, coupon: Coupon) -> CouponRead:
    return CouponRead(
        id=coupon.id, code=coupon.code, percent=coupon.percent, amount_off=coupon.amount_off,
        max_uses=coupon.max_uses, max_uses_per_user=coupon.max_uses_per_user,
        used=_used(db, coupon.id), expires_at=coupon.expires_at, active=coupon.active,
    )


def _owned_event(db: Session, user: User, event_id: int) -> Event:
    event = db.get(Event, event_id)
    if event is None or not event.active:
        raise EventNotFoundError
    check_can_manage(user, event)
    return event


# ---------- organizador ----------
def create(db: Session, user: User, event_id: int, data: CouponCreate) -> CouponRead:
    _owned_event(db, user, event_id)
    coupon = Coupon(
        event_id=event_id, code=data.code, percent=data.percent, amount_off=data.amount_off,
        max_uses=data.max_uses, max_uses_per_user=data.max_uses_per_user, expires_at=data.expires_at,
    )
    try:
        with db.begin_nested():  # savepoint: o erro de duplicidade não invalida o resto da transação
            db.add(coupon)
            db.flush()
    except IntegrityError:
        raise CouponExistsError("Já existe um cupom com este código neste evento") from None
    return _read(db, coupon)


def list_for_event(db: Session, user: User, event_id: int) -> list[CouponRead]:
    _owned_event(db, user, event_id)
    rows = db.scalars(select(Coupon).where(Coupon.event_id == event_id).order_by(Coupon.id.desc()))
    return [_read(db, c) for c in rows]


def deactivate(db: Session, user: User, coupon_id: int) -> None:
    coupon = db.get(Coupon, coupon_id)
    if coupon is None:
        raise CouponNotFoundError
    _owned_event(db, user, coupon.event_id)
    coupon.active = False


# ---------- participante ----------
def check_usable(db: Session, coupon: Coupon | None, registration: Registration, event_id: int) -> Coupon:
    if coupon is None or coupon.event_id != event_id or not coupon.active:
        raise InvalidCouponError("Cupom inválido para este evento")
    if coupon.expires_at is not None and coupon.expires_at <= datetime.now(UTC):
        raise InvalidCouponError("Este cupom venceu")
    if coupon.max_uses is not None and _used(db, coupon.id, except_registration=registration.id) >= coupon.max_uses:
        raise InvalidCouponError("Este cupom já foi usado o máximo de vezes")
    if coupon.max_uses_per_user is not None:
        used_by_user = _used_by_user(db, coupon.id, registration.user_id, except_registration=registration.id)
        if used_by_user >= coupon.max_uses_per_user:
            raise InvalidCouponError("Você já usou este cupom o máximo de vezes permitido")
    return coupon


def _supersede_pending(db: Session, registration: Registration) -> None:
    """O valor mudou: a cobrança em aberto (com o valor antigo) deixa de valer."""
    for p in db.scalars(select(Payment).where(Payment.registration_id == registration.id, Payment.status == PENDING)):
        p.status = FAILED


def apply(db: Session, user: User, registration_id: int, code: str) -> CouponQuote:
    from app.services.tickets import price_of

    registration, ticket, event = payments.own_pending(db, user, registration_id)
    if registration.paid_at is not None or ticket.value <= 0:
        raise InvalidCouponError("Esta inscrição não precisa de pagamento")
    coupon = db.scalar(select(Coupon).where(Coupon.event_id == event.id, Coupon.code == code.strip().upper()))
    check_usable(db, coupon, registration, event.id)
    registration.coupon_id = coupon.id
    _supersede_pending(db, registration)
    db.flush()
    base_price = price_of(registration, ticket)
    return CouponQuote(
        code=coupon.code, percent=coupon.percent, amount_off=coupon.amount_off,
        original=base_price, final=discounted(base_price, coupon),
    )


def remove(db: Session, user: User, registration_id: int) -> None:
    registration, _, _ = payments.own_pending(db, user, registration_id)
    if registration.paid_at is None and registration.coupon_id is not None:
        registration.coupon_id = None
        _supersede_pending(db, registration)
        db.flush()
