"""Associa imagens enviadas a usuários, eventos e esportes.

Ordem segura: grava o arquivo NOVO, aponta o registro para ele e só depois de o commit
dar certo apaga o ANTIGO (quem chama usa `images.delete(old)` após o commit). Assim, uma
falha no meio nunca deixa o registro apontando para um arquivo que não existe mais.
"""
from typing import Literal

from sqlalchemy.orm import Session

from app.core.exceptions import SportNotFoundError
from app.models import Event, Sport, User
from app.services import events as events_service
from app.services import images
from app.services.images import Kind

UserImageField = Literal["icon", "banner"]
_USER_KINDS = {"icon": Kind.AVATAR, "banner": Kind.USER_BANNER}
_SPORT_KINDS = {"icon": Kind.SPORT_ICON, "banner": Kind.SPORT_BANNER}


def _replace(db: Session, obj, field: str, new_path: str | None) -> str | None:
    """Troca o valor do campo e devolve o caminho antigo (para apagar depois do commit)."""
    old = getattr(obj, field)
    setattr(obj, field, new_path)
    try:
        db.flush()
    except Exception:
        images.delete(new_path)  # não deixa arquivo órfão se o banco recusar
        raise
    return old


def set_user_image(db: Session, user: User, field: UserImageField, data: bytes) -> str | None:
    return _replace(db, user, field, images.save(data, _USER_KINDS[field]))


def clear_user_image(db: Session, user: User, field: UserImageField) -> str | None:
    return _replace(db, user, field, None)


def set_event_banner(db: Session, user: User, event_id: int, data: bytes) -> tuple[Event, str | None]:
    event = events_service.get_event(db, event_id)
    events_service.check_can_manage(user, event)
    return event, _replace(db, event, "banner", images.save(data, Kind.EVENT_BANNER))


def clear_event_banner(db: Session, user: User, event_id: int) -> tuple[Event, str | None]:
    event = events_service.get_event(db, event_id)
    events_service.check_can_manage(user, event)
    return event, _replace(db, event, "banner", None)


def _get_sport(db: Session, sport_id: int) -> Sport:
    sport = db.get(Sport, sport_id)
    if sport is None:
        raise SportNotFoundError("Esporte não encontrado")
    return sport


def set_sport_image(db: Session, sport_id: int, field: UserImageField, data: bytes) -> tuple[Sport, str | None]:
    sport = _get_sport(db, sport_id)
    return sport, _replace(db, sport, field, images.save(data, _SPORT_KINDS[field]))


def clear_sport_image(db: Session, sport_id: int, field: UserImageField) -> tuple[Sport, str | None]:
    sport = _get_sport(db, sport_id)
    return sport, _replace(db, sport, field, None)
