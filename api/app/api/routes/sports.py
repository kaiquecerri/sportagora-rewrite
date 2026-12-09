from fastapi import APIRouter, HTTPException, UploadFile

from app.api.deps import CurrentAdmin, DbSession
from app.core.exceptions import (
    ImageTooLargeError,
    InvalidImageError,
    SportNotFoundError,
)
from app.schemas import SportRead
from app.services import events as events_service
from app.services import images, media
from app.services.media import UserImageField

router = APIRouter(prefix="/sports", tags=["sports"])


@router.get("", response_model=list[SportRead])
def list_sports(db: DbSession):
    return events_service.list_sports(db)


@router.put("/{sport_id}/{field}", response_model=SportRead)
def upload_sport_image(sport_id: int, field: UserImageField, file: UploadFile, _: CurrentAdmin, db: DbSession):
    """Só administrador: define o ícone (`icon`) ou o banner (`banner`) de um esporte."""
    try:
        sport, old = media.set_sport_image(db, sport_id, field, images.read_limited(file.file))
    except SportNotFoundError:
        raise HTTPException(404, detail="Esporte não encontrado")
    except ImageTooLargeError as exc:
        raise HTTPException(413, detail=str(exc))
    except InvalidImageError as exc:
        raise HTTPException(415, detail=str(exc))
    db.commit()
    images.delete(old)
    return sport


@router.delete("/{sport_id}/{field}", response_model=SportRead)
def remove_sport_image(sport_id: int, field: UserImageField, _: CurrentAdmin, db: DbSession):
    try:
        sport, old = media.clear_sport_image(db, sport_id, field)
    except SportNotFoundError:
        raise HTTPException(404, detail="Esporte não encontrado")
    db.commit()
    images.delete(old)
    return sport
