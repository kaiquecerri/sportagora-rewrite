from fastapi import APIRouter

from app.api.deps import CurrentUser, DbSession
from app.schemas.badge import BadgeRead
from app.services import badges as badges_service

router = APIRouter(tags=["badges"])


@router.get("/users/me/badges", response_model=list[BadgeRead])
def my_badges(user: CurrentUser, db: DbSession):
    return badges_service.my_badges(db, user.id)
