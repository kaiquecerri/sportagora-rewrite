from typing import Annotated

from fastapi import APIRouter, HTTPException, Query, Response, UploadFile, status

from app.api.deps import CurrentOrganizer, CurrentUser, DbSession
from app.core.exceptions import (
    EventAlreadyStartedError,
    EventNotFoundError,
    ImageTooLargeError,
    InvalidEventDatesError,
    InvalidImageError,
    NotEventOwnerError,
    PlanLimitError,
    SportNotFoundError,
)
from app.schemas import (
    EventCreate,
    EventFilters,
    EventPage,
    EventRead,
    EventUpdate,
    RepeatIn,
)
from app.services import calendar as calendar_service
from app.services import events as events_service
from app.services import favorites as favorites_service
from app.services import images, media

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


@router.get("/{event_id}/calendar.ics")
def event_calendar(event_id: int, db: DbSession):
    try:
        event = events_service.get_event(db, event_id)
    except EventNotFoundError:
        raise NOT_FOUND
    return Response(
        calendar_service.event_ics(event),
        media_type="text/calendar; charset=utf-8",
        headers={"Content-Disposition": f'attachment; filename="evento-{event.id}.ics"'},
    )


@router.post("", response_model=EventRead, status_code=status.HTTP_201_CREATED)
def create_event(data: EventCreate, user: CurrentOrganizer, db: DbSession):
    try:
        event = events_service.create_event(db, user, data)
    except SportNotFoundError:
        raise HTTPException(status.HTTP_422_UNPROCESSABLE_CONTENT, detail="Esporte não encontrado")
    except PlanLimitError as exc:
        raise HTTPException(status.HTTP_409_CONFLICT, detail=str(exc))
    db.commit()
    # commit expira os atributos (inclusive sport/address): recarrega com os joins
    return events_service.get_event(db, event.id)


@router.post("/{event_id}/repeat", response_model=list[EventRead], status_code=status.HTTP_201_CREATED)
def repeat_event(event_id: int, data: RepeatIn, user: CurrentOrganizer, db: DbSession):
    """Repete o evento nas próximas semanas/meses (cópias com os mesmos ingressos, sem inscrições)."""
    try:
        with db.begin_nested():  # tudo ou nada: estourar o limite do plano não deixa cópias pela metade
            copies = events_service.repeat_event(db, user, event_id, data)
    except EventNotFoundError:
        raise NOT_FOUND
    except NotEventOwnerError:
        raise HTTPException(status.HTTP_403_FORBIDDEN, detail="Você não pode alterar este evento")
    except PlanLimitError as exc:
        raise HTTPException(status.HTTP_409_CONFLICT, detail=str(exc))
    ids = [c.id for c in copies]
    db.commit()
    return [events_service.get_event(db, i) for i in ids]


@router.post("/{event_id}/clone", response_model=EventRead, status_code=status.HTTP_201_CREATED)
def clone_event(event_id: int, user: CurrentOrganizer, db: DbSession):
    """Duplica o evento com 1 clique (mesmos dados e ingressos, data provisória para ajustar)."""
    try:
        with db.begin_nested():
            copy = events_service.clone_event(db, user, event_id)
    except EventNotFoundError:
        raise NOT_FOUND
    except NotEventOwnerError:
        raise HTTPException(status.HTTP_403_FORBIDDEN, detail="Você não pode alterar este evento")
    except PlanLimitError as exc:
        raise HTTPException(status.HTTP_409_CONFLICT, detail=str(exc))
    copy_id = copy.id
    db.commit()
    return events_service.get_event(db, copy_id)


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


@router.put("/{event_id}/banner", response_model=EventRead)
def upload_event_banner(event_id: int, file: UploadFile, user: CurrentOrganizer, db: DbSession):
    """Define (ou troca) a imagem de capa do evento. Só o dono ou um administrador."""
    try:
        _, old = media.set_event_banner(db, user, event_id, images.read_limited(file.file))
    except EventNotFoundError:
        raise NOT_FOUND
    except NotEventOwnerError:
        raise HTTPException(status.HTTP_403_FORBIDDEN, detail="Você não pode alterar este evento")
    except ImageTooLargeError as exc:
        raise HTTPException(413, detail=str(exc))
    except InvalidImageError as exc:
        raise HTTPException(415, detail=str(exc))
    db.commit()
    images.delete(old)
    return events_service.get_event(db, event_id)


# ---------- favoritos ----------
favorites_router = APIRouter(tags=["favorites"])


@favorites_router.get("/users/me/favorites", response_model=list[EventRead])
def my_favorites(user: CurrentUser, db: DbSession):
    return favorites_service.my_events(db, user)


@favorites_router.put("/events/{event_id}/favorite", status_code=status.HTTP_204_NO_CONTENT)
def favorite_event(event_id: int, user: CurrentUser, db: DbSession):
    try:
        favorites_service.add(db, user, event_id)
    except EventNotFoundError:
        raise NOT_FOUND
    db.commit()


@favorites_router.delete("/events/{event_id}/favorite", status_code=status.HTTP_204_NO_CONTENT)
def unfavorite_event(event_id: int, user: CurrentUser, db: DbSession):
    favorites_service.remove(db, user, event_id)
    db.commit()
