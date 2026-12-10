from typing import Annotated

from fastapi import APIRouter, HTTPException, Query, status

from app.api.deps import CurrentUser, DbSession
from app.core.exceptions import PlaceNotFoundError, SportNotFoundError
from app.schemas.place import (
    PlaceAreaFilters,
    PlaceCreate,
    PlaceFilters,
    PlaceMarker,
    PlacePage,
    PlaceRead,
)
from app.services import places as places_service

router = APIRouter(prefix="/places", tags=["places"])


@router.get("", response_model=list[PlaceRead])
def list_places(filters: Annotated[PlaceFilters, Query()], db: DbSession):
    """Mapa público: só locais aprovados (os outros status são do painel de admin)."""
    return places_service.list_places(db, filters.model_copy(update={"status": "aprovado"}))


@router.get("/map", response_model=list[PlaceMarker])
def map_places(filters: Annotated[PlaceAreaFilters, Query()], db: DbSession):
    """Pinos da região visível do mapa (leve: id, nome e posição)."""
    return places_service.map_markers(db, filters)


@router.get("/search", response_model=PlacePage)
def search_places(filters: Annotated[PlaceAreaFilters, Query()], db: DbSession):
    """Lista paginada da região, do mais perto para o mais longe quando `lat`/`lng` são enviados."""
    return places_service.search(db, filters)


@router.get("/{place_id}", response_model=PlaceRead)
def get_place(place_id: int, db: DbSession):
    try:
        return places_service.get_public(db, place_id)
    except PlaceNotFoundError:
        raise HTTPException(status.HTTP_404_NOT_FOUND, detail="Local não encontrado")


@router.post("", response_model=PlaceRead, status_code=status.HTTP_201_CREATED)
def suggest_place(data: PlaceCreate, user: CurrentUser, db: DbSession):
    try:
        place = places_service.create_place(db, user, data)
    except SportNotFoundError:
        raise HTTPException(status.HTTP_422_UNPROCESSABLE_CONTENT, detail="Esporte não encontrado")
    result = places_service.read_one(db, place)
    db.commit()
    return result
