"""Avaliações de eventos: só quem fez check-in, e só depois que o evento terminou."""
from datetime import UTC, datetime

from sqlalchemy import func, select
from sqlalchemy.dialects.postgresql import insert
from sqlalchemy.orm import Session

from app.core.exceptions import EventNotFoundError, ReviewNotAllowedError
from app.models import Event, Registration, Review, Ticket, User
from app.schemas.review import MyReview, ReviewIn, ReviewRead, ReviewSummary


def _event(db: Session, event_id: int) -> Event:
    event = db.get(Event, event_id)
    if event is None or not event.active:
        raise EventNotFoundError
    return event


def can_review(db: Session, user: User, event: Event) -> bool:
    if event.ends_at > datetime.now(UTC):
        return False
    return db.scalar(
        select(func.count())
        .select_from(Registration)
        .join(Ticket, Ticket.id == Registration.ticket_id)
        .where(Ticket.event_id == event.id, Registration.user_id == user.id, Registration.used_at.is_not(None))
    ) > 0


def summary(db: Session, event_id: int, limit: int = 50) -> ReviewSummary:
    _event(db, event_id)
    average, count = db.execute(
        select(func.avg(Review.rating), func.count()).where(Review.event_id == event_id)
    ).one()
    rows = db.execute(
        select(Review, User.name)
        .join(User, User.id == Review.user_id)
        .where(Review.event_id == event_id)
        .order_by(Review.id.desc())
        .limit(limit)
    ).all()
    return ReviewSummary(
        average=round(float(average), 1) if average is not None else None,
        count=count,
        items=[
            ReviewRead(rating=r.rating, comment=r.comment, author=name.split(" ")[0], created_at=r.created_at)
            for r, name in rows
        ],
    )


def mine(db: Session, user: User, event_id: int) -> MyReview:
    event = _event(db, event_id)
    review = db.scalar(select(Review).where(Review.event_id == event_id, Review.user_id == user.id))
    return MyReview(
        can_review=can_review(db, user, event),
        rating=review.rating if review else None,
        comment=review.comment if review else None,
    )


def save(db: Session, user: User, event_id: int, data: ReviewIn) -> None:
    """Cria ou atualiza a avaliação do usuário."""
    event = _event(db, event_id)
    if not can_review(db, user, event):
        raise ReviewNotAllowedError("Só quem compareceu pode avaliar o evento, depois que ele terminar")
    stmt = insert(Review).values(event_id=event_id, user_id=user.id, rating=data.rating, comment=data.comment)
    db.execute(
        stmt.on_conflict_do_update(
            constraint="uq_review_event_user",
            set_={"rating": data.rating, "comment": data.comment, "updated_at": func.now()},
        )
    )


def delete(db: Session, user: User, event_id: int) -> None:
    db.query(Review).filter(Review.event_id == event_id, Review.user_id == user.id).delete()
