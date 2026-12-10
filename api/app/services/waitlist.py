"""Lista de espera: quando o ingresso esgota, a pessoa entra na fila; ao abrir uma vaga, o PRIMEIRO
da fila recebe a vaga automaticamente (grátis: já inscrito; pago: reserva por `payment_hold_minutes`
para pagar). Se não pagar a tempo, a reserva vence e a vaga passa para o próximo."""
from datetime import UTC, datetime

from sqlalchemy import delete, func, select
from sqlalchemy.orm import Session

from app.core.config import settings
from app.core.exceptions import (
    AlreadyRegisteredError,
    AlreadyWaitingError,
    EventClosedError,
    NotSoldOutError,
    TicketNotFoundError,
)
from app.models import AccountStatus, Event, Ticket, User, WaitlistEntry
from app.services import notifications
from app.services import tickets as tickets_service


def _now() -> datetime:
    return datetime.now(UTC)


def position(db: Session, entry: WaitlistEntry) -> int:
    return db.scalar(
        select(func.count()).select_from(WaitlistEntry).where(
            WaitlistEntry.ticket_id == entry.ticket_id, WaitlistEntry.id <= entry.id
        )
    )


def join(db: Session, user: User, ticket_id: int) -> tuple[WaitlistEntry, int]:
    ticket = tickets_service._lock_ticket(db, ticket_id)
    event = tickets_service._event_of(db, ticket)
    if event.ends_at <= _now():
        raise EventClosedError("O evento já terminou")
    if ticket.value > 0:
        from app.services import payments

        payments.release_expired(db, ticket.id)  # reservas vencidas devolvem a vaga antes de contar
        db.refresh(ticket)
    if ticket.sold < ticket.quantity:
        raise NotSoldOutError("Ainda há vagas: faça a inscrição")
    if tickets_service.has_registration(db, user.id, event.id):
        raise AlreadyRegisteredError("Você já tem uma inscrição neste evento")
    entry = db.scalar(select(WaitlistEntry).where(WaitlistEntry.ticket_id == ticket.id, WaitlistEntry.user_id == user.id))
    if entry is not None:
        raise AlreadyWaitingError("Você já está na lista de espera deste ingresso")
    entry = WaitlistEntry(ticket_id=ticket.id, user_id=user.id)
    db.add(entry)
    db.flush()
    pos = position(db, entry)
    notifications.notify(
        db, user.id, "Você está na lista de espera",
        f"{event.title}: você é o {pos}º da fila. Avisamos assim que abrir uma vaga.", f"/events/{event.id}", email=False,
    )
    return entry, pos


def leave(db: Session, user: User, ticket_id: int) -> None:
    deleted = db.execute(
        delete(WaitlistEntry).where(WaitlistEntry.ticket_id == ticket_id, WaitlistEntry.user_id == user.id)
    ).rowcount
    if not deleted:
        raise TicketNotFoundError("Você não está na lista de espera")


def my_entries(db: Session, user: User) -> list[tuple[WaitlistEntry, Ticket, Event, int]]:
    from app.services.events import upcoming_floor

    rows = db.execute(
        select(WaitlistEntry, Ticket, Event)
        .join(Ticket, WaitlistEntry.ticket_id == Ticket.id)
        .join(Event, Ticket.event_id == Event.id)
        .where(
            WaitlistEntry.user_id == user.id, Event.active.is_(True), Event.ends_at > _now(),
            Event.starts_at >= upcoming_floor(),
        )
        .order_by(Event.starts_at, WaitlistEntry.id)
    ).all()
    return [(e, t, ev, position(db, e)) for e, t, ev in rows]


def promote(db: Session, ticket: Ticket) -> int:
    """Dá as vagas livres do ingresso a quem está na fila (ordem de chegada). Devolve quantos entraram.

    Chame depois de liberar vaga. Trava a linha do ingresso; usuários que já não podem receber
    (conta desativada, já inscritos no evento) são pulados e saem da fila."""
    locked = db.scalar(
        select(Ticket).where(Ticket.id == ticket.id).with_for_update().execution_options(populate_existing=True)
    )
    if locked is None:
        return 0
    event = db.get(Event, locked.event_id)
    if event is None or not event.active or event.ends_at <= _now():
        db.execute(delete(WaitlistEntry).where(WaitlistEntry.ticket_id == locked.id))
        return 0
    promoted = 0
    while locked.sold < locked.quantity:
        entry = db.scalar(
            select(WaitlistEntry).where(WaitlistEntry.ticket_id == locked.id).order_by(WaitlistEntry.id).limit(1)
            .with_for_update(skip_locked=True)
        )
        if entry is None:
            break
        user = db.get(User, entry.user_id)
        db.delete(entry)
        db.flush()
        if (
            user is None
            or user.status is not AccountStatus.ATIVADA
            or user.email_verified_at is None
            or tickets_service.has_registration(db, user.id, event.id)
        ):
            continue
        tickets_service.create_registration(db, user, locked)
        # já tem a vaga: sai das outras filas do mesmo evento
        other_tickets = select(Ticket.id).where(Ticket.event_id == event.id)
        db.execute(delete(WaitlistEntry).where(WaitlistEntry.user_id == user.id, WaitlistEntry.ticket_id.in_(other_tickets)))
        if locked.value > 0:
            body = f"{event.title}: abriu uma vaga para você! Pague em até {settings.payment_hold_minutes} minutos para garantir."
        else:
            body = f"{event.title}: abriu uma vaga e você já está inscrito. O QR code está em Meus ingressos."
        notifications.notify(db, user.id, "Vaga liberada na lista de espera", body, "/me/registrations")
        promoted += 1
    db.flush()
    return promoted
