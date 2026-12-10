"""Eventos favoritos do usuário."""
from sqlalchemy import select
from sqlalchemy.dialects.postgresql import insert
from sqlalchemy.orm import Session, joinedload

from app.core.exceptions import EventNotFoundError
from app.models import Event, Favorite, User
from app.services.events import attach_ticket_summary


def add(db: Session, user: User, event_id: int) -> None:
    """Idempotente: favoritar duas vezes não dá erro."""
    event = db.get(Event, event_id)
    if event is None or not event.active:
        raise EventNotFoundError
    db.execute(
        insert(Favorite).values(user_id=user.id, event_id=event_id).on_conflict_do_nothing(constraint="uq_favorite_user_event")
    )


def remove(db: Session, user: User, event_id: int) -> None:
    db.query(Favorite).filter(Favorite.user_id == user.id, Favorite.event_id == event_id).delete()


def my_events(db: Session, user: User, limit: int = 100) -> list[Event]:
    """Favoritos ativos, mais recentemente salvos primeiro (eventos já encerrados continuam na lista)."""
    events = list(
        db.scalars(
            select(Event)
            .join(Favorite, Favorite.event_id == Event.id)
            .where(Favorite.user_id == user.id, Event.active.is_(True))
            .options(joinedload(Event.sport), joinedload(Event.address))
            .order_by(Favorite.id.desc())
            .limit(limit)
        ).unique()
    )
    return attach_ticket_summary(db, events)
