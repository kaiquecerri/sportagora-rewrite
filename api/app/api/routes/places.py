from typing import Annotated

from fastapi import APIRouter, HTTPException, Query, Response, UploadFile, status

from app.api.deps import CurrentUser, DbSession
from app.core.exceptions import (
    ExtraNotFoundError,
    ImageTooLargeError,
    InvalidImageError,
    PhotoNotAllowedError,
    PlaceNotFoundError,
    SportNotFoundError,
)
from app.schemas.event_extras import PhotoRead
from app.schemas.place import (
    PlaceAreaFilters,
    PlaceCreate,
    PlaceFilters,
    PlaceMarker,
    PlacePage,
    PlaceRead,
)
from app.schemas.review import ReviewIn, ReviewSummary
from app.services import images, place_extras
from app.services import photos as photos_service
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


# ---------- avaliações e fotos ----------
@router.get("/{place_id}/reviews", response_model=ReviewSummary)
def place_reviews(place_id: int, db: DbSession):
    try:
        return place_extras.summary(db, place_id)
    except PlaceNotFoundError:
        raise HTTPException(status.HTTP_404_NOT_FOUND, detail="Local não encontrado")


@router.put("/{place_id}/reviews", status_code=status.HTTP_204_NO_CONTENT)
def review_place(place_id: int, data: ReviewIn, user: CurrentUser, db: DbSession):
    try:
        place_extras.upsert_review(db, user, place_id, data)
    except PlaceNotFoundError:
        raise HTTPException(status.HTTP_404_NOT_FOUND, detail="Local não encontrado")
    db.commit()
    return Response(status_code=status.HTTP_204_NO_CONTENT)


@router.get("/{place_id}/photos", response_model=list[PhotoRead])
def place_photos(place_id: int, db: DbSession):
    try:
        return place_extras.list_photos(db, place_id)
    except PlaceNotFoundError:
        raise HTTPException(status.HTTP_404_NOT_FOUND, detail="Local não encontrado")


@router.post("/{place_id}/photos", response_model=PhotoRead, status_code=status.HTTP_201_CREATED)
def add_place_photo(place_id: int, file: UploadFile, user: CurrentUser, db: DbSession):
    try:
        data = images.read_limited(file.file)
        photo = place_extras.add_photo(db, user, place_id, data)
    except PlaceNotFoundError:
        raise HTTPException(status.HTTP_404_NOT_FOUND, detail="Local não encontrado")
    except PhotoNotAllowedError as exc:
        raise HTTPException(status.HTTP_403_FORBIDDEN, detail=str(exc))
    except ImageTooLargeError as exc:
        raise HTTPException(413, detail=str(exc))
    except InvalidImageError as exc:
        raise HTTPException(415, detail=str(exc))
    result = photos_service.to_read(photo)
    db.commit()
    return result


photos_router = APIRouter(tags=["places"])


@photos_router.post("/place-photos/{photo_id}/report", status_code=status.HTTP_204_NO_CONTENT)
def report_place_photo(photo_id: int, user: CurrentUser, db: DbSession):
    try:
        place_extras.report_photo(db, user, photo_id)
    except ExtraNotFoundError:
        raise HTTPException(status.HTTP_404_NOT_FOUND, detail="Foto não encontrada")
    except PhotoNotAllowedError as exc:
        raise HTTPException(status.HTTP_403_FORBIDDEN, detail=str(exc))
    db.commit()
    return Response(status_code=status.HTTP_204_NO_CONTENT)


@photos_router.delete("/place-photos/{photo_id}", status_code=status.HTTP_204_NO_CONTENT)
def remove_place_photo(photo_id: int, user: CurrentUser, db: DbSession):
    try:
        path = place_extras.remove_photo(db, user, photo_id)
    except ExtraNotFoundError:
        raise HTTPException(status.HTTP_404_NOT_FOUND, detail="Foto não encontrada")
    except PhotoNotAllowedError as exc:
        raise HTTPException(status.HTTP_403_FORBIDDEN, detail=str(exc))
    db.commit()
    images.delete(path)
    return Response(status_code=status.HTTP_204_NO_CONTENT)
