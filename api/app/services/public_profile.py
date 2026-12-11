"""Perfil público: o que qualquer pessoa pode ver de um usuário (sem e-mail, sem dados de contato)."""
from sqlalchemy import select
from sqlalchemy.orm import Session

from app.core.exceptions import ExtraNotFoundError
from app.models import (
    AccountStatus,
    Event,
    EventPhoto,
    Place,
    PlacePhoto,
    Registration,
    Sport,
    Ticket,
    User,
)
from app.schemas.badge import HistoryItem, PublicPhoto, PublicProfile
from app.services import badges

HISTORY_LIMIT = 30
PHOTO_LIMIT = 24


def get(db: Session, user_id: int) -> PublicProfile:
    user = db.get(User, user_id)
    if user is None or user.status != AccountStatus.ATIVADA:
        raise ExtraNotFoundError("Usuário não encontrado")
    history_rows = db.execute(
        select(Event.id, Event.title, Sport.name, Event.starts_at)
        .select_from(Registration)
        .join(Ticket, Ticket.id == Registration.ticket_id)
        .join(Event, Event.id == Ticket.event_id)
        .join(Sport, Sport.id == Event.sport_id)
        .where(Registration.user_id == user_id, Registration.used_at.isnot(None), Event.active.is_(True))
        .order_by(Event.starts_at.desc())
        .limit(HISTORY_LIMIT)
    ).all()
    event_photos = db.execute(
        select(EventPhoto.path, Event.id, Event.title)
        .join(Event, Event.id == EventPhoto.event_id)
        .where(EventPhoto.user_id == user_id, EventPhoto.status == "aprovada", Event.active.is_(True))
        .order_by(EventPhoto.id.desc())
        .limit(PHOTO_LIMIT)
    ).all()
    place_photos = db.execute(
        select(PlacePhoto.path, Place.id, Place.name)
        .join(Place, Place.id == PlacePhoto.place_id)
        .where(PlacePhoto.user_id == user_id, PlacePhoto.status == "aprovada", Place.status == "aprovado")
        .order_by(PlacePhoto.id.desc())
        .limit(PHOTO_LIMIT)
    ).all()
    photos = [PublicPhoto(path=p, kind="event", target_id=i, target_name=n) for p, i, n in event_photos]
    photos += [PublicPhoto(path=p, kind="place", target_id=i, target_name=n) for p, i, n in place_photos]
    return PublicProfile(
        id=user.id,
        name=user.name,
        icon=user.icon,
        banner=user.banner,
        member_since=user.created_at,
        events_attended=badges.completed_count(db, user_id),
        badges=badges.my_badges(db, user_id),
        history=[HistoryItem(event_id=i, title=t, sport=s, starts_at=d) for i, t, s, d in history_rows],
        photos=photos[:PHOTO_LIMIT],
    )
