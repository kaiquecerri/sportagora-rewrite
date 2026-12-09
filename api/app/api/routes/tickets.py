from fastapi import APIRouter, HTTPException, status

from app.api.deps import CurrentOrganizer, CurrentUser, DbSession
from app.core.exceptions import (
    EventClosedError,
    EventNotFoundError,
    InvalidTicketQuantityError,
    NotEventOwnerError,
    SoldOutError,
    TicketNotFoundError,
)
from app.schemas import RegistrationRead, TicketCreate, TicketRead, TicketUpdate
from app.services import tickets as tickets_service

router = APIRouter(tags=["tickets"])

_FORBIDDEN = "Você não pode alterar este evento"


@router.get("/events/{event_id}/tickets", response_model=list[TicketRead])
def list_tickets(event_id: int, db: DbSession):
    try:
        return tickets_service.list_tickets(db, event_id)
    except EventNotFoundError:
        raise HTTPException(status.HTTP_404_NOT_FOUND, detail="Evento não encontrado")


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
    result = TicketRead.model_validate(ticket)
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
    result = TicketRead.model_validate(ticket)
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
    except (SoldOutError, EventClosedError) as exc:
        raise HTTPException(status.HTTP_409_CONFLICT, detail=str(exc))
    result = RegistrationRead.build(registration, ticket, event)
    db.commit()  # solta o lock da linha do ingresso
    return result
