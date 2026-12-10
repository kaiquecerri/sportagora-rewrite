"""Planos de organizador.

O plano limita quantos eventos ATIVOS (que ainda não terminaram) a pessoa mantém ao mesmo tempo.
A compra vale por 30 dias (pagamento único pelo mesmo checkout dos ingressos; renovar é comprar de
novo). Vencido o prazo, volta ao plano gratuito, sem apagar nada: só não dá para criar mais eventos
além do limite gratuito.
"""
from dataclasses import dataclass
from datetime import UTC, datetime, timedelta
from decimal import Decimal

from sqlalchemy import func, select
from sqlalchemy.orm import Session

from app.core.config import settings
from app.core.exceptions import PlanLimitError, PlanNotFoundError
from app.models import Event, Payment, PermissionType, User
from app.models.payment import PENDING
from app.services import payment_providers

DAYS = 30


@dataclass(frozen=True)
class Plan:
    code: str
    name: str
    price: Decimal
    max_events: int | None  # None = sem limite


PLANS = {
    "gratis": Plan("gratis", "Gratuito", Decimal(0), 3),
    "organizador": Plan("organizador", "Organizador", Decimal("19.90"), 20),
    "pro": Plan("pro", "Pro", Decimal("49.90"), None),
}


def _now() -> datetime:
    return datetime.now(UTC)


def effective_plan(user: User) -> Plan:
    """Plano em vigor: o comprado, enquanto não vencer; senão o gratuito."""
    if user.plan != "gratis" and user.plan_expires_at and user.plan_expires_at > _now():
        return PLANS[user.plan]
    return PLANS["gratis"]


def active_events(db: Session, user: User) -> int:
    from app.services.events import upcoming_floor

    return db.scalar(
        select(func.count()).select_from(Event).where(
            Event.user_id == user.id, Event.active.is_(True), Event.ends_at > _now(),
            Event.starts_at >= upcoming_floor(),
        )
    ) or 0


def ensure_can_create_event(db: Session, user: User) -> None:
    """Chame com a linha do usuário travada (FOR UPDATE): evita criar 2 eventos de uma vez no limite."""
    if user.permission == PermissionType.ADMINISTRADOR:
        return
    plan = effective_plan(user)
    if plan.max_events is not None and active_events(db, user) >= plan.max_events:
        raise PlanLimitError(
            f"O plano {plan.name} permite {plan.max_events} eventos ativos ao mesmo tempo. "
            "Assine um plano maior ou encerre um evento."
        )


def lock_user(db: Session, user: User) -> User:
    return db.scalar(select(User).where(User.id == user.id).with_for_update())


def start_plan_payment(db: Session, user: User, code: str) -> Payment:
    plan = PLANS.get(code)
    if plan is None or plan.price <= 0:
        raise PlanNotFoundError("Plano não encontrado")
    existing = db.scalar(
        select(Payment).where(
            Payment.user_id == user.id, Payment.plan == code, Payment.status == PENDING,
            Payment.created_at > _now() - timedelta(minutes=settings.payment_hold_minutes),
        )
    )
    if existing is not None and existing.checkout_url:
        return existing
    payment = Payment(user_id=user.id, amount=plan.price, provider=settings.payment_provider, plan=code)
    db.add(payment)
    db.flush()
    checkout = payment_providers.get_provider().create_checkout(
        payment_id=payment.id,
        title=f"Sport Agora - plano {plan.name} ({DAYS} dias)",
        amount=payment.amount,
        payer_email=user.email,
        expires_at=_now() + timedelta(minutes=settings.payment_hold_minutes),
        return_path="/planos",
    )
    payment.provider_ref = checkout.ref
    payment.checkout_url = checkout.url
    db.flush()
    return payment


def grant(db: Session, payment: Payment) -> None:
    """Ativa (ou renova) o plano comprado: soma 30 dias ao que ainda restar."""
    user = db.get(User, payment.user_id)
    start = max(_now(), user.plan_expires_at or _now()) if user.plan == payment.plan else _now()
    user.plan = payment.plan
    user.plan_expires_at = start + timedelta(days=DAYS)
    db.flush()


def revoke(db: Session, payment: Payment) -> None:
    user = db.get(User, payment.user_id)
    if user.plan == payment.plan:
        user.plan_expires_at = _now()
    db.flush()
