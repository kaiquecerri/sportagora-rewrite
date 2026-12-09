from fastapi import APIRouter

from app.api.deps import DbSession
from app.schemas import SportRead
from app.services import events as events_service

router = APIRouter(prefix="/sports", tags=["sports"])


@router.get("", response_model=list[SportRead])
def list_sports(db: DbSession):
    return events_service.list_sports(db)
