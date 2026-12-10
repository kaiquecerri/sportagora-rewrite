"""Números do organizador: inscrições, presença, receita e fila de espera dos seus eventos."""
from datetime import timedelta
from decimal import Decimal

from sqlalchemy import Date, case, cast, func, select
from sqlalchemy.orm import Session

from app.models import Event, Registration, Ticket, User, WaitlistEntry
from app.schemas.dashboard import Dashboard, DashboardDay, DashboardEvent


def organizer_dashboard(db: Session, user: User, days: int = 14) -> Dashboard:
    paid = Registration.paid_at.is_not(None)
    rows = db.execute(
        select(
            Event.id,
            Event.title,
            Event.starts_at,
            func.coalesce(func.sum(Ticket.quantity), 0),
        )
        .join(Ticket, Ticket.event_id == Event.id, isouter=True)
        .where(Event.user_id == user.id, Event.active.is_(True))
        .group_by(Event.id)
        .order_by(Event.starts_at.desc())
    ).all()
    ids = [r[0] for r in rows]

    reg = {
        event_id: (confirmed, pending, used, revenue)
        for event_id, confirmed, pending, used, revenue in db.execute(
            select(
                Ticket.event_id,
                func.count().filter(paid),
                func.count().filter(~paid),
                func.count().filter(Registration.used_at.is_not(None)),
                func.coalesce(func.sum(case((paid, Registration.price_paid), else_=0)), 0),
            )
            .select_from(Registration)
            .join(Ticket, Ticket.id == Registration.ticket_id)
            .where(Ticket.event_id.in_(ids))
            .group_by(Ticket.event_id)
        )
    }
    wait = dict(
        db.execute(
            select(Ticket.event_id, func.count())
            .select_from(WaitlistEntry)
            .join(Ticket, Ticket.id == WaitlistEntry.ticket_id)
            .where(Ticket.event_id.in_(ids))
            .group_by(Ticket.event_id)
        ).all()
    )

    per_event = []
    for event_id, title, starts_at, capacity in rows:
        confirmed, pending, used, revenue = reg.get(event_id, (0, 0, 0, Decimal(0)))
        per_event.append(
            DashboardEvent(
                event_id=event_id, title=title, starts_at=starts_at, capacity=int(capacity),
                confirmed=confirmed, pending=pending, checked_in=used, waitlist=wait.get(event_id, 0),
                revenue=Decimal(revenue),
            )
        )

    since = func.now() - timedelta(days=days - 1)
    day = cast(func.timezone("America/Sao_Paulo", Registration.paid_at), Date)
    counts = {
        d: c
        for d, c in db.execute(
            select(day, func.count())
            .select_from(Registration)
            .join(Ticket, Ticket.id == Registration.ticket_id)
            .where(Ticket.event_id.in_(ids), paid, Registration.paid_at >= since)
            .group_by(day)
        )
    }
    today = db.scalar(select(cast(func.timezone("America/Sao_Paulo", func.now()), Date)))
    last_days = [
        DashboardDay(day=today - timedelta(days=i), count=counts.get(today - timedelta(days=i), 0))
        for i in range(days - 1, -1, -1)
    ]
    return Dashboard(
        events=len(per_event),
        confirmed=sum(e.confirmed for e in per_event),
        checked_in=sum(e.checked_in for e in per_event),
        waitlist=sum(e.waitlist for e in per_event),
        revenue=sum((e.revenue for e in per_event), Decimal(0)),
        per_event=per_event,
        last_days=last_days,
    )
