from fastapi import APIRouter, HTTPException, status

from app.api.deps import CurrentUser, DbSession
from app.core.exceptions import ExtraNotFoundError
from app.schemas.badge import BadgeRead, PublicProfile
from app.services import badges as badges_service
from app.services import public_profile as public_profile_service

router = APIRouter(tags=["badges"])


@router.get("/users/me/badges", response_model=list[BadgeRead])
def my_badges(user: CurrentUser, db: DbSession):
    return badges_service.my_badges(db, user.id)


@router.get("/users/{user_id}/public", response_model=PublicProfile)
def public_profile(user_id: int, db: DbSession):
    """Perfil que qualquer pessoa pode abrir: nome, selos, histórico de eventos e fotos postadas."""
    try:
        return public_profile_service.get(db, user_id)
    except ExtraNotFoundError:
        raise HTTPException(status.HTTP_404_NOT_FOUND, detail="Usuário não encontrado")
