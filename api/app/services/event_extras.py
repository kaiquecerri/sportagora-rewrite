"""Patrocinadores, resultados e galeria de fotos do evento."""
from datetime import UTC, datetime

from sqlalchemy import delete, func, select
from sqlalchemy.orm import Session

from app.core.exceptions import (
    EventNotFoundError,
    ExtraNotFoundError,
    PhotoNotAllowedError,
)
from app.models import (
    Event,
    EventPhoto,
    EventResult,
    EventSponsor,
    Registration,
    Ticket,
    User,
)
from app.schemas.event_extras import PhotoRead, ResultsIn, clean_url
from app.services import images, moderation, notifications, photos
from app.services.events import check_can_manage
from app.services.images import Kind

MAX_SPONSORS = 8
MAX_PHOTOS_PER_USER = 20


def _event(db: Session, event_id: int) -> Event:
    event = db.get(Event, event_id)
    if event is None or not event.active:
        raise EventNotFoundError
    return event


# ---------- patrocinadores ----------
def list_sponsors(db: Session, event_id: int) -> list[EventSponsor]:
    _event(db, event_id)
    return list(db.scalars(select(EventSponsor).where(EventSponsor.event_id == event_id).order_by(EventSponsor.id)))


def add_sponsor(db: Session, user: User, event_id: int, name: str, url: str | None, logo: bytes) -> EventSponsor:
    event = _event(db, event_id)
    check_can_manage(user, event)
    name = name.strip()
    if not name or len(name) > 80:
        raise ValueError("Informe o nome do patrocinador (até 80 caracteres)")
    url = clean_url(url)
    if len(list_sponsors(db, event_id)) >= MAX_SPONSORS:
        raise ValueError(f"Máximo de {MAX_SPONSORS} patrocinadores por evento")
    sponsor = EventSponsor(event_id=event_id, name=name, url=url, logo=images.save(logo, Kind.SPONSOR_LOGO))
    db.add(sponsor)
    try:
        db.flush()
    except Exception:
        images.delete(sponsor.logo)
        raise
    return sponsor


def remove_sponsor(db: Session, user: User, sponsor_id: int) -> str:
    sponsor = db.get(EventSponsor, sponsor_id)
    if sponsor is None:
        raise ExtraNotFoundError("Patrocinador não encontrado")
    check_can_manage(user, _event(db, sponsor.event_id))
    logo = sponsor.logo
    db.delete(sponsor)
    db.flush()
    return logo


# ---------- resultados ----------
def list_results(db: Session, event_id: int) -> list[EventResult]:
    _event(db, event_id)
    return list(db.scalars(select(EventResult).where(EventResult.event_id == event_id).order_by(EventResult.position)))


def set_results(db: Session, user: User, event_id: int, data: ResultsIn) -> list[EventResult]:
    event = _event(db, event_id)
    check_can_manage(user, event)
    db.execute(delete(EventResult).where(EventResult.event_id == event_id))
    db.add_all(
        EventResult(event_id=event_id, position=i, name=item.name.strip(), detail=(item.detail or "").strip() or None)
        for i, item in enumerate(data.items, start=1)
    )
    db.flush()
    return list_results(db, event_id)


# ---------- galeria ----------
def list_photos(db: Session, event_id: int) -> list[PhotoRead]:
    """Só as aprovadas pelo organizador aparecem para todo mundo."""
    _event(db, event_id)
    rows = db.scalars(
        select(EventPhoto).where(EventPhoto.event_id == event_id, EventPhoto.status == "aprovada").order_by(EventPhoto.id.desc())
    )
    return [photos.to_read(p) for p in rows]


def pending_photos(db: Session, user: User, event_id: int) -> list[PhotoRead]:
    """Fila de aprovação: só o organizador (ou admin) vê."""
    check_can_manage(user, _event(db, event_id))
    rows = db.scalars(
        select(EventPhoto).where(EventPhoto.event_id == event_id, EventPhoto.status == "pendente").order_by(EventPhoto.id)
    )
    return [photos.to_read(p) for p in rows]


def my_pending(db: Session, user: User, event_id: int) -> int:
    return db.scalar(
        select(func.count()).select_from(EventPhoto).where(
            EventPhoto.event_id == event_id, EventPhoto.user_id == user.id, EventPhoto.status == "pendente"
        )
    ) or 0


def _checked_in(db: Session, user_id: int, event_id: int) -> bool:
    return (
        db.scalar(
            select(Registration.id)
            .join(Ticket, Ticket.id == Registration.ticket_id)
            .where(Ticket.event_id == event_id, Registration.user_id == user_id, Registration.used_at.isnot(None))
            .limit(1)
        )
        is not None
    )


def add_photo(db: Session, user: User, event_id: int, data: bytes) -> EventPhoto:
    """Foto do organizador entra direto; a dos participantes espera a aprovação dele."""
    event = _event(db, event_id)
    is_manager = event.user_id == user.id
    if not is_manager:
        if event.starts_at > datetime.now(UTC):
            raise PhotoNotAllowedError("As fotos abrem quando o evento começa")
        if not _checked_in(db, user.id, event_id):
            raise PhotoNotAllowedError("Só quem fez check-in no evento pode enviar fotos")
        mine = db.scalar(select(func.count()).select_from(EventPhoto).where(EventPhoto.event_id == event_id, EventPhoto.user_id == user.id)) or 0
        if mine >= MAX_PHOTOS_PER_USER:
            raise PhotoNotAllowedError(f"Limite de {MAX_PHOTOS_PER_USER} fotos por pessoa")
    flagged = moderation.scan(data).needs_review
    photo = EventPhoto(
        event_id=event_id, user_id=user.id, path=images.save(data, Kind.GALLERY),
        status="aprovada" if is_manager and not flagged else "pendente", flagged=flagged,
    )
    db.add(photo)
    try:
        db.flush()
    except Exception:
        images.delete(photo.path)
        raise
    if photo.status == "pendente" and not is_manager:
        notifications.notify(
            db, event.user_id, "Foto aguardando aprovação",
            f'Há uma foto nova para aprovar em "{event.title}".', f"/events/{event_id}", email=False,
        )
    return photo


def moderate_photo(db: Session, user: User, photo_id: int, action: str) -> tuple[EventPhoto, str | None]:
    """Aprova ou recusa. Recusar apaga o arquivo (devolvido para ser removido após o commit)."""
    photo = photos.get_event_photo(db, photo_id)
    check_can_manage(user, _event(db, photo.event_id))
    if action == "approve":
        photo.status = "aprovada"
        db.flush()
        return photo, None
    path = photo.path
    db.delete(photo)
    db.flush()
    return photo, path


def report_photo(db: Session, user: User, photo_id: int) -> None:
    photo = photos.get_event_photo(db, photo_id)
    if photo.status != "aprovada":
        raise ExtraNotFoundError("Foto não encontrada")
    photos.report(db, user, "event", photo)


def remove_photo(db: Session, user: User, photo_id: int) -> str:
    photo = db.get(EventPhoto, photo_id)
    if photo is None:
        raise ExtraNotFoundError("Foto não encontrada")
    if photo.user_id != user.id:
        check_can_manage(user, _event(db, photo.event_id))
    path = photo.path
    db.delete(photo)
    db.flush()
    return path
