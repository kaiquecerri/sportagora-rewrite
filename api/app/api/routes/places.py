from typing import Annotated

from fastapi import APIRouter, HTTPException, Query, status

from app.api.deps import CurrentUser, DbSession
from app.core.exceptions import SportNotFoundError
from app.schemas.place import PlaceCreate, PlaceFilters, PlaceRead
from app.services import places as places_service

router = APIRouter(prefix="/places", tags=["places"])


@router.get("", response_model=list[PlaceRead])
def list_places(filters: Annotated[PlaceFilters, Query()], db: DbSession):
    """Mapa público: só locais aprovados (os outros status são do painel de admin)."""
    return places_service.list_places(db, filters.model_copy(update={"status": "aprovado"}))


@router.post("", response_model=PlaceRead, status_code=status.HTTP_201_CREATED)
def suggest_place(data: PlaceCreate, user: CurrentUser, db: DbSession):
    try:
        place = places_service.create_place(db, user, data)
    except SportNotFoundError:
        raise HTTPException(status.HTTP_422_UNPROCESSABLE_CONTENT, detail="Esporte não encontrado")
    result = places_service.read_one(db, place)
    db.commit()
    return result
