from typing import Literal

from fastapi import APIRouter, HTTPException, UploadFile

from app.api.deps import CurrentUser, DbSession
from app.core.exceptions import ImageTooLargeError, InvalidImageError
from app.models import PermissionType
from app.schemas import UserRead
from app.services import images, media

router = APIRouter(prefix="/users", tags=["users"])

ImageField = Literal["icon", "banner"]


@router.get("/me", response_model=UserRead)
def read_me(user: CurrentUser):
    return user


@router.post("/me/organizer", response_model=UserRead)
def become_organizer(user: CurrentUser, db: DbSession):
    """Vira organizador com um clique (por enquanto sem pagamento). Admin e organizador não mudam."""
    if user.permission == PermissionType.COMUM:
        user.permission = PermissionType.ORGANIZADOR
        db.commit()
    return user


@router.put("/me/{field}", response_model=UserRead)
def upload_my_image(field: ImageField, file: UploadFile, user: CurrentUser, db: DbSession):
    """Troca a foto de perfil (`icon`) ou o banner (`banner`) do usuário logado."""
    try:
        old = media.set_user_image(db, user, field, images.read_limited(file.file))
    except ImageTooLargeError as exc:
        raise HTTPException(413, detail=str(exc))
    except InvalidImageError as exc:
        raise HTTPException(415, detail=str(exc))
    db.commit()
    images.delete(old)
    return user


@router.delete("/me/{field}", response_model=UserRead)
def remove_my_image(field: ImageField, user: CurrentUser, db: DbSession):
    old = media.clear_user_image(db, user, field)
    db.commit()
    images.delete(old)
    return user


