"""Avaliações e fotos de locais do Pratique."""
from sqlalchemy import func, select
from sqlalchemy.dialects.postgresql import insert
from sqlalchemy.orm import Session

from app.core.exceptions import (
    ExtraNotFoundError,
    PhotoNotAllowedError,
    PlaceNotFoundError,
)
from app.models import Place, PlacePhoto, PlaceReview, User
from app.models.place import APPROVED
from app.models.user import PermissionType
from app.schemas.event_extras import PhotoRead
from app.schemas.review import ReviewIn, ReviewRead, ReviewSummary
from app.services import images
from app.services.images import Kind

MAX_PHOTOS_PER_USER = 5


def _place(db: Session, place_id: int) -> Place:
    place = db.scalar(select(Place).where(Place.id == place_id, Place.status == APPROVED))
    if place is None:
        raise PlaceNotFoundError("Local não encontrado")
    return place


def summary(db: Session, place_id: int) -> ReviewSummary:
    _place(db, place_id)
    avg, count = db.execute(
        select(func.avg(PlaceReview.rating), func.count()).where(PlaceReview.place_id == place_id)
    ).one()
    rows = db.execute(
        select(PlaceReview, User.name)
        .join(User, User.id == PlaceReview.user_id)
        .where(PlaceReview.place_id == place_id)
        .order_by(PlaceReview.id.desc())
        .limit(50)
    ).all()
    items = [ReviewRead(rating=r.rating, comment=r.comment, author=name, created_at=r.created_at) for r, name in rows]
    return ReviewSummary(average=round(float(avg), 2) if avg is not None else None, count=count, items=items)


def upsert_review(db: Session, user: User, place_id: int, data: ReviewIn) -> None:
    _place(db, place_id)
    stmt = insert(PlaceReview).values(
        place_id=place_id, user_id=user.id, rating=data.rating, comment=data.comment
    )
    db.execute(
        stmt.on_conflict_do_update(
            constraint="uq_place_review_user", set_={"rating": data.rating, "comment": data.comment}
        )
    )


def list_photos(db: Session, place_id: int) -> list[PhotoRead]:
    _place(db, place_id)
    rows = db.scalars(select(PlacePhoto).where(PlacePhoto.place_id == place_id).order_by(PlacePhoto.id.desc()))
    return [PhotoRead(id=p.id, user_id=p.user_id, path=p.path, created_at=p.created_at) for p in rows]


def add_photo(db: Session, user: User, place_id: int, data: bytes) -> PlacePhoto:
    _place(db, place_id)
    mine = db.scalar(
        select(func.count()).select_from(PlacePhoto).where(PlacePhoto.place_id == place_id, PlacePhoto.user_id == user.id)
    )
    if mine >= MAX_PHOTOS_PER_USER:
        raise PhotoNotAllowedError(f"Limite de {MAX_PHOTOS_PER_USER} fotos por pessoa neste local")
    photo = PlacePhoto(place_id=place_id, user_id=user.id, path=images.save(data, Kind.GALLERY))
    db.add(photo)
    try:
        db.flush()
    except Exception:
        images.delete(photo.path)
        raise
    return photo


def remove_photo(db: Session, user: User, photo_id: int) -> str:
    photo = db.get(PlacePhoto, photo_id)
    if photo is None:
        raise ExtraNotFoundError("Foto não encontrada")
    if photo.user_id != user.id and user.permission is not PermissionType.ADMINISTRADOR:
        raise PhotoNotAllowedError("Você não pode remover esta foto")
    path = photo.path
    db.delete(photo)
    db.flush()
    return path
