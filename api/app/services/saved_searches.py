"""Busca salva: avisa o usuário quando um evento novo bate com o filtro salvo."""
from sqlalchemy import func, select
from sqlalchemy.orm import Session

from app.core.exceptions import SavedSearchLimitError, SavedSearchNotFoundError
from app.models import Event, SavedSearch, User
from app.schemas import SavedSearchIn

MAX_PER_USER = 10


def create(db: Session, user: User, data: SavedSearchIn) -> SavedSearch:
    total = db.scalar(select(func.count()).select_from(SavedSearch).where(SavedSearch.user_id == user.id))
    if total >= MAX_PER_USER:
        raise SavedSearchLimitError(f"Você já tem o máximo de {MAX_PER_USER} buscas salvas")
    saved = SavedSearch(
        user_id=user.id, sport_id=data.sport_id,
        uf=data.uf.strip().upper() if data.uf else None,
        city=data.city.strip() if data.city else None,
        q=data.q.strip() if data.q else None,
    )
    db.add(saved)
    db.flush()
    return saved


def list_mine(db: Session, user: User) -> list[SavedSearch]:
    return list(db.scalars(select(SavedSearch).where(SavedSearch.user_id == user.id).order_by(SavedSearch.id.desc())))


def delete(db: Session, user: User, saved_search_id: int) -> None:
    deleted = db.query(SavedSearch).filter(SavedSearch.id == saved_search_id, SavedSearch.user_id == user.id).delete()
    if not deleted:
        raise SavedSearchNotFoundError("Busca salva não encontrada")


def _matches(saved: SavedSearch, event: Event) -> bool:
    if saved.sport_id is not None and saved.sport_id != event.sport_id:
        return False
    if saved.uf is not None and saved.uf != event.address.uf:
        return False
    if saved.city is not None and saved.city.lower() != event.address.city.lower():
        return False
    return saved.q is None or saved.q.lower() in event.title.lower()


def notify_matches(db: Session, event: Event) -> None:
    """Chame depois de publicar um evento: avisa quem salvou uma busca que bate com ele."""
    from app.services import notifications

    notified: set[int] = set()
    for saved in db.scalars(select(SavedSearch)):
        if saved.user_id == event.user_id or saved.user_id in notified or not _matches(saved, event):
            continue
        notified.add(saved.user_id)
        notifications.notify(
            db, saved.user_id, "Novo evento no seu alerta de busca",
            f"\"{event.title}\" acabou de ser publicado e bate com uma busca que você salvou.",
            f"/events/{event.id}",
        )
