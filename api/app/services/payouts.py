"""Repasse aos organizadores: saldo por evento e registro dos pagamentos feitos (por Pix, fora do site)."""
from datetime import UTC, datetime, timedelta
from decimal import ROUND_HALF_UP, Decimal

from sqlalchemy import func, select
from sqlalchemy.orm import Session, load_only

from app.core.config import settings
from app.core.exceptions import EventNotFoundError, PayoutNotAllowedError
from app.models import Event, Payout, Registration, Ticket, User
from app.schemas.payout import (
    AdminBalance,
    EventBalance,
    MyPayouts,
    PayoutCreate,
    PayoutRead,
)
from app.services import notifications

CENT = Decimal("0.01")


def _balances(db: Session, organizer_id: int | None = None, event_id: int | None = None) -> list[tuple[Event, User, EventBalance]]:
    gross = (
        select(Ticket.event_id.label("event_id"), func.coalesce(func.sum(Registration.price_paid), 0).label("gross"))
        .select_from(Registration)
        .join(Ticket, Ticket.id == Registration.ticket_id)
        .where(Registration.paid_at.is_not(None))
        .group_by(Ticket.event_id)
        .subquery()
    )
    paid = (
        select(Payout.event_id.label("event_id"), func.sum(Payout.amount).label("paid"))
        .group_by(Payout.event_id)
        .subquery()
    )
    q = (
        select(Event, User, func.coalesce(gross.c.gross, 0), func.coalesce(paid.c.paid, 0))
        .options(load_only(Event.id, Event.title, Event.ends_at, Event.user_id), load_only(User.id, User.name, User.pix_key))
        .join(User, User.id == Event.user_id)
        .join(gross, gross.c.event_id == Event.id, isouter=True)
        .join(paid, paid.c.event_id == Event.id, isouter=True)
        .where((func.coalesce(gross.c.gross, 0) > 0) | (func.coalesce(paid.c.paid, 0) > 0))
        .order_by(Event.ends_at.desc(), Event.id.desc())
    )
    if organizer_id is not None:
        q = q.where(Event.user_id == organizer_id)
    if event_id is not None:
        q = q.where(Event.id == event_id)
    now = datetime.now(UTC)
    platform_pct, gateway_pct = Decimal(settings.platform_fee_percent), Decimal(settings.mp_fee_percent)
    out = []
    for event, organizer, g, p in db.execute(q).all():
        g, p = Decimal(g), Decimal(p)
        platform_fee = (g * platform_pct / 100).quantize(CENT, rounding=ROUND_HALF_UP)
        gateway_fee = (g * gateway_pct / 100).quantize(CENT, rounding=ROUND_HALF_UP)
        fee = platform_fee + gateway_fee
        net = g - fee
        balance = net - p
        available_at = event.ends_at + timedelta(days=settings.payout_hold_days)
        if balance < 0:
            status = "acerto"
        elif balance == 0:
            status = "quitado"
        else:
            status = "a_pagar" if available_at <= now else "aguardando"
        out.append((event, organizer, EventBalance(
            event_id=event.id, title=event.title, ends_at=event.ends_at, gross=g, platform_fee=platform_fee, gateway_fee=gateway_fee, fee=fee, net=net,
            paid=p, balance=balance, available_at=available_at, status=status,
        )))
    return out


def _read(payout: Payout, title: str) -> PayoutRead:
    return PayoutRead(id=payout.id, event_id=payout.event_id, event_title=title, amount=payout.amount, note=payout.note, created_at=payout.created_at)


# ---------- organizador ----------
def my_payouts(db: Session, user: User) -> MyPayouts:
    rows = db.execute(
        select(Payout, Event.title).join(Event, Event.id == Payout.event_id).where(Payout.user_id == user.id).order_by(Payout.id.desc()).limit(100)
    ).all()
    return MyPayouts(
        platform_fee_percent=Decimal(settings.platform_fee_percent),
        gateway_fee_percent=Decimal(settings.mp_fee_percent),
        fee_percent=Decimal(settings.platform_fee_percent) + Decimal(settings.mp_fee_percent),
        hold_days=settings.payout_hold_days,
        pix_key=user.pix_key,
        events=[b for _, _, b in _balances(db, organizer_id=user.id)],
        payouts=[_read(p, title) for p, title in rows],
    )


def set_pix_key(db: Session, user: User, pix_key: str | None) -> None:
    user.pix_key = pix_key
    db.flush()


# ---------- administrador ----------
def admin_balances(db: Session, status: str | None = None, limit: int = 20, offset: int = 0) -> tuple[list[AdminBalance], int]:
    rows = [
        AdminBalance(**b.model_dump(), organizer_id=o.id, organizer_name=o.name, pix_key=o.pix_key)
        for _, o, b in _balances(db)
    ]
    rows = [r for r in rows if status is None or r.status == status]
    return rows[offset : offset + limit], len(rows)


def history(db: Session, limit: int = 20, offset: int = 0) -> tuple[list[PayoutRead], int]:
    total = db.scalar(select(func.count()).select_from(Payout)) or 0
    rows = db.execute(
        select(Payout, Event.title).join(Event, Event.id == Payout.event_id).order_by(Payout.id.desc()).limit(limit).offset(offset)
    ).all()
    return [_read(p, title) for p, title in rows], total


def register_payout(db: Session, admin: User, data: PayoutCreate) -> PayoutRead:
    """Registra um repasse já feito. Trava o evento para dois cliques não passarem do saldo."""
    event = db.scalar(select(Event).where(Event.id == data.event_id).with_for_update())
    if event is None:
        raise EventNotFoundError
    found = _balances(db, event_id=event.id)
    if not found:
        raise PayoutNotAllowedError("Este evento não tem valor a repassar")
    _, organizer, balance = found[0]
    if balance.status == "aguardando":
        raise PayoutNotAllowedError(
            f"O saldo só é liberado {settings.payout_hold_days} dias depois do evento (a partir de {balance.available_at:%d/%m/%Y})"
        )
    if data.amount > balance.balance:
        raise PayoutNotAllowedError(f"Valor maior que o saldo a repassar (R$ {max(balance.balance, Decimal(0))})")
    payout = Payout(event_id=event.id, user_id=organizer.id, amount=data.amount, note=data.note, created_by=admin.id)
    db.add(payout)
    db.flush()
    notifications.notify(
        db, organizer.id, "Repasse enviado",
        f"Enviamos R$ {data.amount} referente a \"{event.title}\" para a sua chave Pix.", "/me/painel",
    )
    return _read(payout, event.title)
