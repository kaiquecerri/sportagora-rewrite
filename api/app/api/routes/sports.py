from fastapi import APIRouter, HTTPException, Response, UploadFile, status

from app.api.deps import CurrentAdmin, CurrentUser, DbSession
from app.core.exceptions import (
    ImageTooLargeError,
    InvalidImageError,
    SportInUseError,
    SportNameTakenError,
    SportNotFoundError,
)
from app.schemas import SportRead
from app.schemas.admin import SportCreate, SportUpdate
from app.services import admin as admin_service
from app.services import events as events_service
from app.services import images, media
from app.services import sport_suggestions as suggestions_service
from app.services.media import UserImageField

router = APIRouter(prefix="/sports", tags=["sports"])


@router.get("", response_model=list[SportRead])
def list_sports(db: DbSession):
    return events_service.list_sports(db)


@router.post("/suggestions", status_code=status.HTTP_201_CREATED)
def suggest_sport(data: SportCreate, user: CurrentUser, db: DbSession):
    """Qualquer usuário logado sugere um esporte que ainda não existe."""
    try:
        suggestions_service.suggest(db, user, data.name)
    except SportNameTakenError as exc:
        raise HTTPException(status.HTTP_409_CONFLICT, detail=str(exc))
    db.commit()
    return {"detail": "Sugestão enviada! Avisaremos quando for analisada."}


@router.post("", response_model=SportRead, status_code=status.HTTP_201_CREATED)
def create_sport(data: SportCreate, _: CurrentAdmin, db: DbSession):
    try:
        sport = admin_service.create_sport(db, data.name)
    except SportNameTakenError as exc:
        raise HTTPException(status.HTTP_409_CONFLICT, detail=str(exc))
    db.commit()
    return sport


@router.patch("/{sport_id}", response_model=SportRead)
def rename_sport(sport_id: int, data: SportUpdate, _: CurrentAdmin, db: DbSession):
    try:
        sport = admin_service.rename_sport(db, sport_id, data.name)
    except SportNotFoundError:
        raise HTTPException(404, detail="Esporte não encontrado")
    except SportNameTakenError as exc:
        raise HTTPException(status.HTTP_409_CONFLICT, detail=str(exc))
    db.commit()
    return sport


@router.delete("/{sport_id}", status_code=status.HTTP_204_NO_CONTENT)
def delete_sport(sport_id: int, _: CurrentAdmin, db: DbSession):
    try:
        old = admin_service.delete_sport(db, sport_id)
    except SportNotFoundError:
        raise HTTPException(404, detail="Esporte não encontrado")
    except SportInUseError as exc:
        raise HTTPException(status.HTTP_409_CONFLICT, detail=str(exc))
    db.commit()
    for path in old:
        images.delete(path)
    return Response(status_code=status.HTTP_204_NO_CONTENT)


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
