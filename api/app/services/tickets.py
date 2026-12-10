"""Ingressos e inscrições.

Concorrência: toda operação que altera `tickets.sold` trava a linha do ingresso
com `SELECT ... FOR UPDATE`. Assim, duas pessoas pegando o último ingresso ao
mesmo tempo são atendidas em fila: a segunda enxerga `sold` já atualizado e
recebe SoldOutError. O CHECK `sold <= quantity` do banco é a última barreira.
"""
from datetime import UTC, datetime
from decimal import Decimal

from sqlalchemy import delete, select
from sqlalchemy.orm import Session

from app.core.exceptions import (
    AlreadyRegisteredError,
    EventClosedError,
    EventNotFoundError,
    InvalidBatchesError,
    InvalidTicketQuantityError,
    RegistrationNotCancellableError,
    RegistrationNotFoundError,
    SoldOutError,
    TicketAlreadyUsedError,
    TicketNotFoundError,
    TicketNotPaidError,
    TransferNotAllowedError,
)
from app.models import Event, Registration, Ticket, TicketBatch, User
from app.schemas import TicketCreate, TicketUpdate
from app.services.events import check_can_manage


def _now() -> datetime:
    return datetime.now(UTC)


def _active_event(db: Session, event_id: int) -> Event:
    event = db.scalar(select(Event).where(Event.id == event_id, Event.active.is_(True)))
    if event is None:
        raise EventNotFoundError("Evento não encontrado")
    return event


def _lock_ticket(db: Session, ticket_id: int) -> Ticket:
    ticket = db.scalar(select(Ticket).where(Ticket.id == ticket_id).with_for_update())
    if ticket is None:
        raise TicketNotFoundError("Ingresso não encontrado")
    return ticket


def _event_of(db: Session, ticket: Ticket) -> Event:
    event = db.get(Event, ticket.event_id)
    if event is None or not event.active:
        raise TicketNotFoundError("Ingresso não encontrado")
    return event


def list_tickets(db: Session, event_id: int) -> list[Ticket]:
    _active_event(db, event_id)
    return list(db.scalars(select(Ticket).where(Ticket.event_id == event_id).order_by(Ticket.id)))


def create_ticket(db: Session, user: User, event_id: int, data: TicketCreate) -> Ticket:
    event = _active_event(db, event_id)
    check_can_manage(user, event)
    if event.ends_at <= _now():
        raise EventClosedError("O evento já terminou")
    ticket = Ticket(
        event_id=event.id, name=data.name, value=data.value, quantity=data.quantity, sold=0
    )
    db.add(ticket)
    db.flush()
    return ticket


def update_ticket(db: Session, user: User, ticket_id: int, data: TicketUpdate) -> Ticket:
    ticket = _lock_ticket(db, ticket_id)
    event = _event_of(db, ticket)
    check_can_manage(user, event)
    if event.ends_at <= _now():
        raise EventClosedError("O evento já terminou")

    changes = {k: v for k, v in data.model_dump(exclude_unset=True).items() if v is not None}
    if "quantity" in changes and changes["quantity"] < ticket.sold:
        raise InvalidTicketQuantityError(
            f"Já foram vendidos {ticket.sold} ingressos: a quantidade não pode ser menor"
        )
    for field, value in changes.items():
        setattr(ticket, field, value)
    db.flush()
    if "quantity" in changes:  # vagas novas: quem está na fila entra
        from app.services import waitlist

        waitlist.promote(db, ticket)
    return ticket


def list_batches(db: Session, ticket_id: int) -> list[TicketBatch]:
    return list(db.scalars(select(TicketBatch).where(TicketBatch.ticket_id == ticket_id).order_by(TicketBatch.position)))


def set_batches(db: Session, user: User, ticket_id: int, batches: list[tuple[int, Decimal]]) -> Ticket:
    """Define os lotes de preço do ingresso (1º lote vale até esgotar, depois o 2º, etc.).

    Só antes da primeira venda: muda o preço dos lotes depois disso bagunçaria o preço já
    travado em quem já comprou. Lista vazia remove os lotes: volta a ser preço fixo (ticket.value).
    """
    ticket = _lock_ticket(db, ticket_id)
    event = _event_of(db, ticket)
    check_can_manage(user, event)
    if ticket.sold > 0:
        raise InvalidBatchesError("Este ingresso já tem venda: não é possível mudar os lotes")
    if batches and sum(q for q, _ in batches) != ticket.quantity:
        raise InvalidBatchesError("A soma das quantidades dos lotes deve ser igual à quantidade do ingresso")

    db.execute(delete(TicketBatch).where(TicketBatch.ticket_id == ticket.id))
    for position, (quantity, value) in enumerate(batches, start=1):
        db.add(TicketBatch(ticket_id=ticket.id, position=position, quantity=quantity, value=value))
    if batches:
        ticket.value = batches[0][1]  # preço "nominal" do ingresso: o do 1º lote
    db.flush()
    return ticket


def register(db: Session, user: User, ticket_id: int) -> tuple[Registration, Ticket, Event]:
    """Reserva 1 ingresso para o usuário (com trava de linha contra overselling)."""
    ticket = _lock_ticket(db, ticket_id)
    event = _event_of(db, ticket)
    if event.ends_at <= _now():
        raise EventClosedError("O evento já terminou")
    already = db.scalar(
        select(Registration.id)
        .join(Ticket, Registration.ticket_id == Ticket.id)
        .where(Registration.user_id == user.id, Ticket.event_id == event.id)
        .limit(1)
    )
    if already is not None:
        raise AlreadyRegisteredError("Você já tem uma inscrição neste evento")
    if ticket.value > 0:
        from app.services import payments

        payments.release_expired(db, ticket.id)  # reservas vencidas devolvem a vaga antes de contar
    if ticket.sold >= ticket.quantity:
        raise SoldOutError("Ingressos esgotados")

    registration = create_registration(db, user, ticket)
    free = ticket.value == 0
    if free:
        from app.services import notifications

        notifications.notify(
            db, user.id, "Inscrição confirmada",
            f"Você está inscrito em {event.title}. Seu QR code está em Meus ingressos.", "/me/registrations",
        )
    return registration, ticket, event


class GroupRegistrationResult:
    """Resultado de uma tentativa, dentro de uma compra em grupo, para um e-mail."""

    def __init__(self, email: str, ok: bool, reason: str | None = None, registration_id: int | None = None):
        self.email = email
        self.ok = ok
        self.reason = reason
        self.registration_id = registration_id


def register_group(db: Session, buyer: User, ticket_id: int, emails: list[str]) -> list[GroupRegistrationResult]:
    """Reserva 1 ingresso deste tipo para cada e-mail da lista (precisam ter conta no Sport Agora).

    Cada pessoa é responsável por pagar a própria vaga depois (ingresso pago já nasce com o prazo
    de pagamento normal). Quem já está inscrito, não tem conta, ou chegou quando já esgotou,
    aparece no resultado em vez de travar a compra inteira."""
    from app.services import notifications

    ticket = _lock_ticket(db, ticket_id)
    event = _event_of(db, ticket)
    if event.ends_at <= _now():
        raise EventClosedError("O evento já terminou")
    if ticket.value > 0:
        from app.services import payments

        payments.release_expired(db, ticket.id)

    results = []
    for raw_email in emails:
        email = raw_email.strip().lower()
        attendee = db.scalar(select(User).where(User.email == email))
        if attendee is None:
            results.append(GroupRegistrationResult(email, False, "sem conta no Sport Agora"))
            continue
        already = db.scalar(
            select(Registration.id)
            .join(Ticket, Registration.ticket_id == Ticket.id)
            .where(Registration.user_id == attendee.id, Ticket.event_id == event.id)
            .limit(1)
        )
        if already is not None:
            results.append(GroupRegistrationResult(email, False, "já estava inscrito"))
            continue
        if ticket.sold >= ticket.quantity:
            results.append(GroupRegistrationResult(email, False, "esgotou durante a compra"))
            continue
        registration = create_registration(db, attendee, ticket)
        if ticket.value == 0:
            notifications.notify(
                db, attendee.id, "Inscrição confirmada",
                f"{buyer.name} te inscreveu em {event.title}. Seu QR code está em Meus ingressos.",
                "/me/registrations",
            )
        else:
            notifications.notify(
                db, attendee.id, "Vaga reservada para você",
                f"{buyer.name} reservou uma vaga para você em {event.title}. Pague em Meus ingressos para garantir.",
                "/me/registrations",
            )
        results.append(GroupRegistrationResult(email, True, registration_id=registration.id))
    return results


def has_registration(db: Session, user_id: int, event_id: int) -> bool:
    return (
        db.scalar(
            select(Registration.id)
            .join(Ticket, Registration.ticket_id == Ticket.id)
            .where(Registration.user_id == user_id, Ticket.event_id == event_id)
            .limit(1)
        )
        is not None
    )


def current_price(db: Session, ticket: Ticket) -> Decimal | None:
    """Preço do PRÓXIMO ingresso a vender (olhando quantos já venderam). None: sem lote, usa
    `ticket.value` direto (preço fixo de sempre)."""
    batches = list(db.scalars(select(TicketBatch).where(TicketBatch.ticket_id == ticket.id).order_by(TicketBatch.position)))
    if not batches:
        return None
    remaining = ticket.sold
    for batch in batches:
        if remaining < batch.quantity:
            return batch.value
        remaining -= batch.quantity
    return batches[-1].value  # não deveria sobrar (soma dos lotes == quantity), mas não deixa sem preço


def price_of(registration: Registration, ticket: Ticket) -> Decimal:
    """Preço cobrado (ou a cobrar) desta inscrição: o lote travado nela, ou o valor fixo do ingresso."""
    return registration.unit_price if registration.unit_price is not None else Decimal(ticket.value)


def create_registration(db: Session, user: User, ticket: Ticket, *, count_as_sold: bool = True) -> Registration:
    """Ocupa uma vaga (ticket já travado e com vaga livre). Grátis nasce paga; os pagos aguardam o pagamento.

    `count_as_sold=False`: a vaga já tinha sido reservada antes (ex.: oferta da lista de espera
    confirmada em `waitlist.claim`) — não soma de novo."""
    unit_price = current_price(db, ticket)  # antes de somar: é o preço de QUEM está comprando agora
    if count_as_sold:
        ticket.sold += 1
    free = ticket.value == 0
    registration = Registration(
        user_id=user.id,
        ticket_id=ticket.id,
        paid_at=_now() if free else None,
        price_paid=Decimal(0) if free else None,
        unit_price=unit_price,
    )
    db.add(registration)
    db.flush()
    db.refresh(registration)
    return registration


def list_user_registrations(
    db: Session, user: User
) -> list[tuple[Registration, Ticket, Event]]:
    rows = db.execute(
        select(Registration, Ticket, Event)
        .join(Ticket, Registration.ticket_id == Ticket.id)
        .join(Event, Ticket.event_id == Event.id)
        .where(Registration.user_id == user.id)
        .order_by(Event.starts_at, Registration.id)
    ).all()
    return [tuple(row) for row in rows]


def check_in(db: Session, user: User, event_id: int, code: str) -> tuple[Registration, Ticket, User]:
    """Portaria: valida o QR e marca o ingresso como usado (uma única vez)."""
    event = _active_event(db, event_id)
    check_can_manage(user, event)
    row = db.execute(
        select(Registration, Ticket)
        .join(Ticket, Registration.ticket_id == Ticket.id)
        .where(Registration.code == code, Ticket.event_id == event.id)
        .with_for_update(of=Registration)
    ).first()
    if row is None:
        raise RegistrationNotFoundError("Ingresso inválido para este evento")
    registration, ticket = row
    if registration.paid_at is None:
        raise TicketNotPaidError("Pagamento deste ingresso ainda não confirmado")
    if registration.used_at is not None:
        raise TicketAlreadyUsedError("Ingresso já utilizado")
    registration.used_at = _now()
    db.flush()
    return registration, ticket, db.get(User, registration.user_id)


def list_attendees(db: Session, user: User, event_id: int) -> list[tuple[Registration, Ticket, User]]:
    event = _active_event(db, event_id)
    check_can_manage(user, event)
    rows = db.execute(
        select(Registration, Ticket, User)
        .join(Ticket, Registration.ticket_id == Ticket.id)
        .join(User, Registration.user_id == User.id)
        .where(Ticket.event_id == event.id)
        .order_by(User.name, Registration.id)
    ).all()
    return [tuple(r) for r in rows]


def cancel_registration(db: Session, user: User, registration_id: int) -> None:
    registration = db.scalar(
        select(Registration).where(Registration.id == registration_id).with_for_update()
    )
    # de outra pessoa = "não encontrada" (não revela que existe)
    if registration is None or registration.user_id != user.id:
        raise RegistrationNotFoundError("Inscrição não encontrada")
    if registration.used_at is not None:
        raise RegistrationNotCancellableError("Ingresso já utilizado")
    if registration.price_paid is not None and registration.price_paid > 0:
        from app.services import payments

        payments.refund_registration(db, user, registration_id)
        return

    ticket = _lock_ticket(db, registration.ticket_id)
    event = db.get(Event, ticket.event_id)
    if event.starts_at <= _now():
        raise RegistrationNotCancellableError("O evento já começou")

    ticket.sold -= 1
    db.delete(registration)
    db.flush()
    from app.services import waitlist

    waitlist.promote(db, ticket)


def transfer_registration(db: Session, user: User, registration_id: int, to_email: str) -> tuple[Registration, Ticket, Event]:
    """Passa um ingresso PAGO para outra pessoa (já com conta no Sport Agora). O QR code continua
    sendo o mesmo: só muda de quem é a inscrição."""
    registration = db.scalar(select(Registration).where(Registration.id == registration_id).with_for_update())
    if registration is None or registration.user_id != user.id:
        raise RegistrationNotFoundError("Inscrição não encontrada")
    if registration.used_at is not None:
        raise TransferNotAllowedError("Ingresso já utilizado")
    if registration.paid_at is None or not registration.price_paid or registration.price_paid <= 0:
        raise TransferNotAllowedError("Só é possível transferir um ingresso pago")

    ticket = db.get(Ticket, registration.ticket_id)
    event = db.get(Event, ticket.event_id)
    if event.starts_at <= _now():
        raise TransferNotAllowedError("O evento já começou")

    email = to_email.strip().lower()
    recipient = db.scalar(select(User).where(User.email == email))
    if recipient is None:
        raise TransferNotAllowedError("Esse e-mail não tem conta no Sport Agora")
    if recipient.id == user.id:
        raise TransferNotAllowedError("Você já é o titular deste ingresso")
    already = db.scalar(
        select(Registration.id)
        .join(Ticket, Registration.ticket_id == Ticket.id)
        .where(Registration.user_id == recipient.id, Ticket.event_id == event.id)
        .limit(1)
    )
    if already is not None:
        raise TransferNotAllowedError("Esse e-mail já está inscrito neste evento")

    registration.user_id = recipient.id
    db.flush()
    from app.services import notifications

    notifications.notify(
        db, recipient.id, "Você recebeu um ingresso",
        f"{user.name} transferiu para você o ingresso de {event.title}. Veja em Meus ingressos.", "/me/registrations",
    )
    notifications.notify(
        db, user.id, "Ingresso transferido",
        f"Seu ingresso de {event.title} agora é de {recipient.email}.", "/me/registrations", email=False,
    )
    return registration, ticket, event
