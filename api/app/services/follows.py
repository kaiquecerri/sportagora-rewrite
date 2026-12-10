"""Seguir organizador: avisa quando ele publica um evento novo."""
from sqlalchemy import select
from sqlalchemy.dialects.postgresql import insert
from sqlalchemy.orm import Session

from app.core.exceptions import UserNotFoundError
from app.models import Follow, PermissionType, User


def get_organizer(db: Session, organizer_id: int) -> User:
    organizer = db.get(User, organizer_id)
    if organizer is None or organizer.permission not in (PermissionType.ORGANIZADOR, PermissionType.ADMINISTRADOR):
        raise UserNotFoundError("Organizador não encontrado")
    return organizer


def is_following(db: Session, follower_id: int, organizer_id: int) -> bool:
    return (
        db.scalar(
            select(Follow.id).where(Follow.follower_id == follower_id, Follow.organizer_id == organizer_id).limit(1)
        )
        is not None
    )


def follow(db: Session, user: User, organizer_id: int) -> None:
    """Idempotente: seguir duas vezes não dá erro."""
    get_organizer(db, organizer_id)
    if organizer_id == user.id:
        return  # não é erro, só não faz nada: ninguém precisa se seguir
    db.execute(
        insert(Follow)
        .values(follower_id=user.id, organizer_id=organizer_id)
        .on_conflict_do_nothing(constraint="uq_follow_follower_organizer")
    )


def unfollow(db: Session, user: User, organizer_id: int) -> None:
    db.query(Follow).filter(Follow.follower_id == user.id, Follow.organizer_id == organizer_id).delete()


def my_follows(db: Session, user: User) -> list[User]:
    return list(
        db.scalars(
            select(User).join(Follow, Follow.organizer_id == User.id).where(Follow.follower_id == user.id).order_by(User.name)
        )
    )


def follower_ids(db: Session, organizer_id: int) -> list[int]:
    return list(db.scalars(select(Follow.follower_id).where(Follow.organizer_id == organizer_id)))
