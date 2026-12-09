from typing import Annotated

from fastapi import APIRouter, HTTPException, Query, Response, status

from app.api.deps import CurrentOrganizer, DbSession
from app.core.exceptions import (
    EventAlreadyStartedError,
    EventNotFoundError,
    InvalidEventDatesError,
    NotEventOwnerError,
    SportNotFoundError,
)
from app.schemas import EventCreate, EventFilters, EventPage, EventRead, EventUpdate
from app.services import events as events_service

router = APIRouter(prefix="/events", tags=["events"])

NOT_FOUND = HTTPException(status.HTTP_404_NOT_FOUND, detail="Evento não encontrado")


@router.get("", response_model=EventPage)
def list_events(filters: Annotated[EventFilters, Query()], db: DbSession):
    items, total = events_service.list_events(db, filters)
    return EventPage(items=items, total=total, limit=filters.limit, offset=filters.offset)


@router.get("/{event_id}", response_model=EventRead)
def read_event(event_id: int, db: DbSession):
    try:
        return events_service.get_event(db, event_id)
    except EventNotFoundError:
        raise NOT_FOUND


@router.post("", response_model=EventRead, status_code=status.HTTP_201_CREATED)
def create_event(data: EventCreate, user: CurrentOrganizer, db: DbSession):
    try:
        event = events_service.create_event(db, user, data)
    except SportNotFoundError:
        raise HTTPException(status.HTTP_422_UNPROCESSABLE_CONTENT, detail="Esporte não encontrado")
    db.commit()
    # commit expira os atributos (inclusive sport/address): recarrega com os joins
    return events_service.get_event(db, event.id)


@router.patch("/{event_id}", response_model=EventRead)
def update_event(event_id: int, data: EventUpdate, user: CurrentOrganizer, db: DbSession):
    try:
        event = events_service.update_event(db, user, event_id, data)
    except EventNotFoundError:
        raise NOT_FOUND
    except NotEventOwnerError:
        raise HTTPException(status.HTTP_403_FORBIDDEN, detail="Você não pode alterar este evento")
    except EventAlreadyStartedError:
        raise HTTPException(status.HTTP_409_CONFLICT, detail="O evento já começou")
    except (InvalidEventDatesError, SportNotFoundError) as exc:
        raise HTTPException(status.HTTP_422_UNPROCESSABLE_CONTENT, detail=str(exc))
    db.commit()
    # commit expira os atributos (inclusive sport/address): recarrega com os joins
    return events_service.get_event(db, event.id)


@router.delete("/{event_id}", status_code=status.HTTP_204_NO_CONTENT)
def delete_event(event_id: int, user: CurrentOrganizer, db: DbSession):
    try:
        events_service.deactivate_event(db, user, event_id)
    except EventNotFoundError:
        raise NOT_FOUND
    except NotEventOwnerError:
        raise HTTPException(status.HTTP_403_FORBIDDEN, detail="Você não pode alterar este evento")
    db.commit()
    return Response(status_code=status.HTTP_204_NO_CONTENT)
