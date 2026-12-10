"""Selos de participação: desbloqueados pela quantidade de eventos em que a pessoa compareceu."""
from sqlalchemy import func, select
from sqlalchemy.orm import Session

from app.models import Registration
from app.schemas.badge import BadgeRead

TIERS = [
    (1, "Primeira prova", "🥉"),
    (5, "Atleta frequente", "🥈"),
    (10, "Veterano", "🥇"),
    (25, "Lenda do Sport Agora", "🏆"),
]


def completed_count(db: Session, user_id: int) -> int:
    return db.scalar(
        select(func.count()).select_from(Registration).where(
            Registration.user_id == user_id, Registration.used_at.isnot(None)
        )
    )


def my_badges(db: Session, user_id: int) -> list[BadgeRead]:
    count = completed_count(db, user_id)
    return [BadgeRead(threshold=t, name=n, icon=i, unlocked=count >= t) for t, n, i in TIERS]
