from typing import Annotated

from fastapi import APIRouter, Form, HTTPException, Response, UploadFile, status

from app.api.deps import CurrentOrganizer, CurrentUser, DbSession
from app.core.exceptions import (
    EventNotFoundError,
    ExtraNotFoundError,
    ImageTooLargeError,
    InvalidImageError,
    NotEventOwnerError,
    PhotoNotAllowedError,
)
from app.schemas.event_extras import (
    PhotoModeration,
    PhotoRead,
    ResultRead,
    ResultsIn,
    SponsorRead,
)
from app.services import event_extras as extras
from app.services import images
from app.services import photos as photos_service

router = APIRouter(tags=["event-extras"])

NOT_FOUND = HTTPException(status.HTTP_404_NOT_FOUND, detail="Evento não encontrado")
FORBIDDEN = HTTPException(status.HTTP_403_FORBIDDEN, detail="Você não pode alterar este evento")


def _read_image(file: UploadFile) -> bytes:
    try:
        return images.read_limited(file.file)
    except ImageTooLargeError as exc:
        raise HTTPException(413, detail=str(exc))


def _image_errors(exc: Exception) -> HTTPException:
    if isinstance(exc, InvalidImageError):
        return HTTPException(415, detail=str(exc))
    return HTTPException(status.HTTP_422_UNPROCESSABLE_CONTENT, detail=str(exc))


# ---------- patrocinadores ----------
@router.get("/events/{event_id}/sponsors", response_model=list[SponsorRead])
def list_sponsors(event_id: int, db: DbSession):
    try:
        return extras.list_sponsors(db, event_id)
    except EventNotFoundError:
        raise NOT_FOUND


@router.post("/events/{event_id}/sponsors", response_model=SponsorRead, status_code=status.HTTP_201_CREATED)
def add_sponsor(
    event_id: int, user: CurrentOrganizer, db: DbSession, file: UploadFile,
    name: Annotated[str, Form()], url: Annotated[str | None, Form()] = None,
):
    data = _read_image(file)
    try:
        sponsor = extras.add_sponsor(db, user, event_id, name, url, data)
    except EventNotFoundError:
        raise NOT_FOUND
    except NotEventOwnerError:
        raise FORBIDDEN
    except (InvalidImageError, ValueError) as exc:
        raise _image_errors(exc)
    result = SponsorRead.model_validate(sponsor)
    db.commit()
    return result


@router.delete("/sponsors/{sponsor_id}", status_code=status.HTTP_204_NO_CONTENT)
def remove_sponsor(sponsor_id: int, user: CurrentOrganizer, db: DbSession):
    try:
        logo = extras.remove_sponsor(db, user, sponsor_id)
    except (ExtraNotFoundError, EventNotFoundError):
        raise HTTPException(status.HTTP_404_NOT_FOUND, detail="Patrocinador não encontrado")
    except NotEventOwnerError:
        raise FORBIDDEN
    db.commit()
    images.delete(logo)
    return Response(status_code=status.HTTP_204_NO_CONTENT)


# ---------- resultados ----------
@router.get("/events/{event_id}/results", response_model=list[ResultRead])
def list_results(event_id: int, db: DbSession):
    try:
        return extras.list_results(db, event_id)
    except EventNotFoundError:
        raise NOT_FOUND


@router.put("/events/{event_id}/results", response_model=list[ResultRead])
def set_results(event_id: int, data: ResultsIn, user: CurrentOrganizer, db: DbSession):
    try:
        rows = extras.set_results(db, user, event_id, data)
    except EventNotFoundError:
        raise NOT_FOUND
    except NotEventOwnerError:
        raise FORBIDDEN
    result = [ResultRead.model_validate(r) for r in rows]
    db.commit()
    return result


# ---------- galeria ----------
@router.get("/events/{event_id}/photos", response_model=list[PhotoRead])
def list_photos(event_id: int, db: DbSession):
    try:
        return extras.list_photos(db, event_id)
    except EventNotFoundError:
        raise NOT_FOUND


@router.post("/events/{event_id}/photos", response_model=PhotoRead, status_code=status.HTTP_201_CREATED)
def add_photo(event_id: int, file: UploadFile, user: CurrentUser, db: DbSession):
    data = _read_image(file)
    try:
        photo = extras.add_photo(db, user, event_id, data)
    except EventNotFoundError:
        raise NOT_FOUND
    except PhotoNotAllowedError as exc:
        raise HTTPException(status.HTTP_403_FORBIDDEN, detail=str(exc))
    except InvalidImageError as exc:
        raise _image_errors(exc)
    result = photos_service.to_read(photo)
    db.commit()
    return result


@router.get("/events/{event_id}/photos/pending", response_model=list[PhotoRead])
def pending_photos(event_id: int, user: CurrentOrganizer, db: DbSession):
    """Fotos esperando a aprovação do organizador."""
    try:
        return extras.pending_photos(db, user, event_id)
    except EventNotFoundError:
        raise NOT_FOUND
    except NotEventOwnerError:
        raise FORBIDDEN


@router.post("/photos/{photo_id}/moderate", status_code=status.HTTP_204_NO_CONTENT)
def moderate_photo(photo_id: int, data: PhotoModeration, user: CurrentOrganizer, db: DbSession):
    try:
        _, path = extras.moderate_photo(db, user, photo_id, data.action)
    except (ExtraNotFoundError, EventNotFoundError):
        raise HTTPException(status.HTTP_404_NOT_FOUND, detail="Foto não encontrada")
    except NotEventOwnerError:
        raise FORBIDDEN
    db.commit()
    images.delete(path)
    return Response(status_code=status.HTTP_204_NO_CONTENT)


@router.post("/photos/{photo_id}/report", status_code=status.HTTP_204_NO_CONTENT)
def report_photo(photo_id: int, user: CurrentUser, db: DbSession):
    try:
        extras.report_photo(db, user, photo_id)
    except ExtraNotFoundError:
        raise HTTPException(status.HTTP_404_NOT_FOUND, detail="Foto não encontrada")
    except PhotoNotAllowedError as exc:
        raise HTTPException(status.HTTP_403_FORBIDDEN, detail=str(exc))
    db.commit()
    return Response(status_code=status.HTTP_204_NO_CONTENT)


@router.delete("/photos/{photo_id}", status_code=status.HTTP_204_NO_CONTENT)
def remove_photo(photo_id: int, user: CurrentUser, db: DbSession):
    try:
        path = extras.remove_photo(db, user, photo_id)
    except (ExtraNotFoundError, EventNotFoundError):
        raise HTTPException(status.HTTP_404_NOT_FOUND, detail="Foto não encontrada")
    except NotEventOwnerError:
        raise HTTPException(status.HTTP_403_FORBIDDEN, detail="Você não pode remover esta foto")
    db.commit()
    images.delete(path)
    return Response(status_code=status.HTTP_204_NO_CONTENT)
