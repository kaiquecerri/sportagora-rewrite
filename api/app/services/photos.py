"""Moderação de fotos: aprovação, denúncia e leitura comum a eventos e locais."""
from sqlalchemy import func, select
from sqlalchemy.dialects.postgresql import insert
from sqlalchemy.orm import Session

from app.core.exceptions import ExtraNotFoundError, PhotoNotAllowedError
from app.models import Event, EventPhoto, PhotoReport, PlacePhoto, User
from app.schemas.event_extras import PhotoRead
from app.services import notifications

HIDE_AFTER_REPORTS = 3  # denúncias de pessoas diferentes tiram a foto do ar até alguém revisar


def to_read(p) -> PhotoRead:
    return PhotoRead(id=p.id, user_id=p.user_id, path=p.path, created_at=p.created_at, status=p.status, flagged=p.flagged)


def report(db: Session, user: User, kind: str, photo) -> None:
    """Registra a denúncia (idempotente) e esconde a foto ao chegar no limite."""
    if photo.user_id == user.id:
        raise PhotoNotAllowedError("Você não pode denunciar a sua própria foto")
    db.execute(
        insert(PhotoReport).values(kind=kind, photo_id=photo.id, reporter_id=user.id).on_conflict_do_nothing(constraint="uq_photo_report")
    )
    count = db.scalar(select(func.count()).select_from(PhotoReport).where(PhotoReport.kind == kind, PhotoReport.photo_id == photo.id))
    if count >= HIDE_AFTER_REPORTS and photo.status == "aprovada":
        photo.status = "recusada"
        if kind == "event":
            event = db.get(Event, photo.event_id)
            if event:
                notifications.notify(
                    db, event.user_id, "Foto ocultada por denúncias",
                    f'Uma foto de "{event.title}" recebeu várias denúncias e saiu da galeria.', f"/events/{event.id}",
                )
    db.flush()


def get_event_photo(db: Session, photo_id: int) -> EventPhoto:
    photo = db.get(EventPhoto, photo_id)
    if photo is None:
        raise ExtraNotFoundError("Foto não encontrada")
    return photo


def get_place_photo(db: Session, photo_id: int) -> PlacePhoto:
    photo = db.get(PlacePhoto, photo_id)
    if photo is None:
        raise ExtraNotFoundError("Foto não encontrada")
    return photo
