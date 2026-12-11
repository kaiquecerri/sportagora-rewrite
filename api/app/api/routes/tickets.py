from fastapi import APIRouter, HTTPException, Response, status

from app.api.deps import CurrentOrganizer, CurrentUser, DbSession
from app.core.exceptions import (
    AlreadyRegisteredError,
    AlreadyWaitingError,
    EventClosedError,
    EventNotFoundError,
    InvalidBatchesError,
    InvalidTicketQuantityError,
    NotEventOwnerError,
    NotSoldOutError,
    RegistrationNotFoundError,
    SoldOutError,
    TicketAlreadyUsedError,
    TicketNotFoundError,
    TicketNotPaidError,
)
from app.schemas import (
    AttendeeRead,
    CheckInIn,
    CheckInResult,
    GroupRegistrationIn,
    GroupRegistrationItem,
    RegistrationRead,
    SetBatchesIn,
    TicketCreate,
    TicketRead,
    TicketUpdate,
    WaitlistRead,
)
from app.services import tickets as tickets_service
from app.services import waitlist as waitlist_service

router = APIRouter(tags=["tickets"])

_FORBIDDEN = "Você não pode alterar este evento"


@router.get("/events/{event_id}/tickets", response_model=list[TicketRead])
def list_tickets(event_id: int, db: DbSession):
    try:
        tickets = tickets_service.list_tickets(db, event_id)
    except EventNotFoundError:
        raise HTTPException(status.HTTP_404_NOT_FOUND, detail="Evento não encontrado")
    return [TicketRead.build(db, t) for t in tickets]


@router.post(
    "/events/{event_id}/tickets", response_model=TicketRead, status_code=status.HTTP_201_CREATED
)
def create_ticket(event_id: int, data: TicketCreate, user: CurrentOrganizer, db: DbSession):
    try:
        ticket = tickets_service.create_ticket(db, user, event_id, data)
    except EventNotFoundError:
        raise HTTPException(status.HTTP_404_NOT_FOUND, detail="Evento não encontrado")
    except NotEventOwnerError:
        raise HTTPException(status.HTTP_403_FORBIDDEN, detail=_FORBIDDEN)
    except EventClosedError as exc:
        raise HTTPException(status.HTTP_409_CONFLICT, detail=str(exc))
    result = TicketRead.build(db, ticket)
    db.commit()
    return result


@router.patch("/tickets/{ticket_id}", response_model=TicketRead)
def update_ticket(ticket_id: int, data: TicketUpdate, user: CurrentOrganizer, db: DbSession):
    try:
        ticket = tickets_service.update_ticket(db, user, ticket_id, data)
    except TicketNotFoundError:
        raise HTTPException(status.HTTP_404_NOT_FOUND, detail="Ingresso não encontrado")
    except NotEventOwnerError:
        raise HTTPException(status.HTTP_403_FORBIDDEN, detail=_FORBIDDEN)
    except EventClosedError as exc:
        raise HTTPException(status.HTTP_409_CONFLICT, detail=str(exc))
    except InvalidTicketQuantityError as exc:
        raise HTTPException(status.HTTP_422_UNPROCESSABLE_CONTENT, detail=str(exc))
    result = TicketRead.build(db, ticket)
    db.commit()
    return result


@router.put("/tickets/{ticket_id}/batches", response_model=TicketRead)
def set_batches(ticket_id: int, data: SetBatchesIn, user: CurrentOrganizer, db: DbSession):
    """Define os lotes de preço do ingresso (1º lote vale até esgotar, depois o 2º, etc.)."""
    try:
        ticket = tickets_service.set_batches(db, user, ticket_id, [(b.quantity, b.value) for b in data.batches])
    except TicketNotFoundError:
        raise HTTPException(status.HTTP_404_NOT_FOUND, detail="Ingresso não encontrado")
    except NotEventOwnerError:
        raise HTTPException(status.HTTP_403_FORBIDDEN, detail=_FORBIDDEN)
    except InvalidBatchesError as exc:
        raise HTTPException(status.HTTP_409_CONFLICT, detail=str(exc))
    result = TicketRead.build(db, ticket)
    db.commit()
    return result


@router.post(
    "/tickets/{ticket_id}/registrations",
    response_model=RegistrationRead,
    status_code=status.HTTP_201_CREATED,
)
def register(ticket_id: int, user: CurrentUser, db: DbSession):
    try:
        registration, ticket, event = tickets_service.register(db, user, ticket_id)
    except TicketNotFoundError:
        raise HTTPException(status.HTTP_404_NOT_FOUND, detail="Ingresso não encontrado")
    except (SoldOutError, EventClosedError, AlreadyRegisteredError) as exc:
        raise HTTPException(status.HTTP_409_CONFLICT, detail=str(exc))
    result = RegistrationRead.build(registration, ticket, event)
    db.commit()  # solta o lock da linha do ingresso
    return result


@router.post(
    "/tickets/{ticket_id}/registrations/group",
    response_model=list[GroupRegistrationItem],
    status_code=status.HTTP_201_CREATED,
)
def register_group(ticket_id: int, data: GroupRegistrationIn, user: CurrentUser, db: DbSession):
    """Reserva 1 vaga para cada e-mail da lista (cada amigo precisa já ter conta no Sport Agora)."""
    try:
        results = tickets_service.register_group(db, user, ticket_id, data.emails)
    except TicketNotFoundError:
        raise HTTPException(status.HTTP_404_NOT_FOUND, detail="Ingresso não encontrado")
    except EventClosedError as exc:
        raise HTTPException(status.HTTP_409_CONFLICT, detail=str(exc))
    db.commit()
    return [
        GroupRegistrationItem(email=r.email, ok=r.ok, reason=r.reason, registration_id=r.registration_id)
        for r in results
    ]


@router.post("/events/{event_id}/check-in", response_model=CheckInResult)
def check_in(event_id: int, data: CheckInIn, user: CurrentOrganizer, db: DbSession):
    try:
        registration, ticket, attendee = tickets_service.check_in(db, user, event_id, data.code)
    except EventNotFoundError:
        raise HTTPException(status.HTTP_404_NOT_FOUND, detail="Evento não encontrado")
    except NotEventOwnerError:
        raise HTTPException(status.HTTP_403_FORBIDDEN, detail=_FORBIDDEN)
    except RegistrationNotFoundError as exc:
        raise HTTPException(status.HTTP_404_NOT_FOUND, detail=str(exc))
    except (TicketNotPaidError, TicketAlreadyUsedError) as exc:
        raise HTTPException(status.HTTP_409_CONFLICT, detail=str(exc))
    result = CheckInResult(
        attendee_name=attendee.name, ticket_name=ticket.name, used_at=registration.used_at
    )
    db.commit()
    return result


@router.get("/events/{event_id}/attendees", response_model=list[AttendeeRead])
def list_attendees(event_id: int, user: CurrentOrganizer, db: DbSession):
    try:
        rows = tickets_service.list_attendees(db, user, event_id)
    except EventNotFoundError:
        raise HTTPException(status.HTTP_404_NOT_FOUND, detail="Evento não encontrado")
    except NotEventOwnerError:
        raise HTTPException(status.HTTP_403_FORBIDDEN, detail=_FORBIDDEN)
    return [
        AttendeeRead(
            registration_id=r.id, name=u.name, ticket_name=t.name, paid_at=r.paid_at, used_at=r.used_at
        )
        for r, t, u in rows
    ]


def _csv_cell(value: object) -> str:
    text = "" if value is None else str(value)
    if text[:1] in ("=", "+", "-", "@", "\t", "\r"):
        text = "'" + text  # evita que a planilha execute o texto como fórmula
    return text


@router.get("/events/{event_id}/attendees.csv")
def export_attendees(event_id: int, user: CurrentOrganizer, db: DbSession):
    import csv
    import io

    try:
        rows = tickets_service.list_attendees(db, user, event_id)
    except EventNotFoundError:
        raise HTTPException(status.HTTP_404_NOT_FOUND, detail="Evento não encontrado")
    except NotEventOwnerError:
        raise HTTPException(status.HTTP_403_FORBIDDEN, detail=_FORBIDDEN)
    out = io.StringIO()
    writer = csv.writer(out)
    writer.writerow(["nome", "ingresso", "situacao", "valor_pago", "pago_em", "checkin_em"])
    for r, t, u in rows:
        situacao = "presente" if r.used_at else ("pago" if r.paid_at else "pendente")
        writer.writerow([
            _csv_cell(u.name), _csv_cell(t.name), situacao, r.price_paid if r.price_paid is not None else "",
            r.paid_at.isoformat() if r.paid_at else "", r.used_at.isoformat() if r.used_at else "",
        ])
    return Response(
        content="﻿" + out.getvalue(), media_type="text/csv; charset=utf-8",
        headers={"Content-Disposition": f'attachment; filename="inscritos-evento-{event_id}.csv"'},
    )


# ---------- lista de espera ----------
@router.post("/tickets/{ticket_id}/waitlist", response_model=WaitlistRead, status_code=status.HTTP_201_CREATED)
def join_waitlist(ticket_id: int, user: CurrentUser, db: DbSession):
    try:
        entry, pos = waitlist_service.join(db, user, ticket_id)
    except TicketNotFoundError:
        raise HTTPException(status.HTTP_404_NOT_FOUND, detail="Ingresso não encontrado")
    except (NotSoldOutError, AlreadyWaitingError, AlreadyRegisteredError, EventClosedError) as exc:
        db.commit()  # a liberação de reservas vencidas, se houve, vale
        raise HTTPException(status.HTTP_409_CONFLICT, detail=str(exc))
    rows = [r for r in waitlist_service.my_entries(db, user) if r[0].id == entry.id]
    e, t, ev, _ = rows[0]
    result = WaitlistRead(
        ticket_id=t.id, ticket_name=t.name, event_id=ev.id, event_title=ev.title,
        event_starts_at=ev.starts_at, position=pos, offered=e.offered_at is not None, claim_deadline=e.claim_deadline,
    )
    db.commit()
    return result


@router.delete("/tickets/{ticket_id}/waitlist", status_code=status.HTTP_204_NO_CONTENT)
def leave_waitlist(ticket_id: int, user: CurrentUser, db: DbSession):
    try:
        waitlist_service.leave(db, user, ticket_id)
    except TicketNotFoundError:
        raise HTTPException(status.HTTP_404_NOT_FOUND, detail="Você não está na lista de espera")
    db.commit()


@router.get("/users/me/waitlist", response_model=list[WaitlistRead])
def my_waitlist(user: CurrentUser, db: DbSession):
    return [
        WaitlistRead(
            ticket_id=t.id, ticket_name=t.name, event_id=ev.id, event_title=ev.title,
            event_starts_at=ev.starts_at, position=pos, offered=e.offered_at is not None, claim_deadline=e.claim_deadline,
        )
        for e, t, ev, pos in waitlist_service.my_entries(db, user)
    ]


@router.post("/tickets/{ticket_id}/waitlist/claim", response_model=RegistrationRead, status_code=status.HTTP_201_CREATED)
def claim_waitlist_offer(ticket_id: int, user: CurrentUser, db: DbSession):
    """Confirma a vaga oferecida pela lista de espera (só ingresso grátis), dentro do prazo."""
    try:
        registration, ticket, event = waitlist_service.claim(db, user, ticket_id)
    except TicketNotFoundError as exc:
        raise HTTPException(status.HTTP_404_NOT_FOUND, detail=str(exc))
    result = RegistrationRead.build(registration, ticket, event)
    db.commit()
    return result
