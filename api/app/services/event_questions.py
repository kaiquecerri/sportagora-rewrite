"""Perguntas e respostas públicas na página do evento."""
from datetime import UTC, datetime

from sqlalchemy import select
from sqlalchemy.orm import Session

from app.core.exceptions import (
    EventNotFoundError,
    QuestionAlreadyAnsweredError,
    QuestionNotFoundError,
)
from app.models import Event, EventQuestion, User
from app.schemas.event_question import QuestionRead
from app.services.events import check_can_manage


def _get_event(db: Session, event_id: int) -> Event:
    event = db.get(Event, event_id)
    if event is None or not event.active:
        raise EventNotFoundError
    return event


def to_read(db: Session, row: EventQuestion) -> QuestionRead:
    asker_name = db.scalar(select(User.name).where(User.id == row.user_id))
    return QuestionRead(
        id=row.id, user_id=row.user_id, asker_name=asker_name or "", question=row.question,
        answer=row.answer, answered_at=row.answered_at, created_at=row.created_at,
    )


def ask(db: Session, user: User, event_id: int, question: str) -> EventQuestion:
    from app.services import notifications

    event = _get_event(db, event_id)
    row = EventQuestion(event_id=event_id, user_id=user.id, question=question)
    db.add(row)
    db.flush()
    notifications.notify(
        db, event.user_id, "Nova pergunta no seu evento",
        f'{user.name} perguntou em "{event.title}": {question}', f"/events/{event.id}",
    )
    return row


def answer(db: Session, organizer: User, question_id: int, answer_text: str) -> EventQuestion:
    from app.services import notifications

    row = db.get(EventQuestion, question_id)
    if row is None:
        raise QuestionNotFoundError("Pergunta não encontrada")
    event = db.get(Event, row.event_id)
    check_can_manage(organizer, event)
    if row.answer is not None:
        raise QuestionAlreadyAnsweredError("Essa pergunta já foi respondida")
    row.answer = answer_text
    row.answered_at = datetime.now(UTC)
    db.flush()
    notifications.notify(
        db, row.user_id, "Sua pergunta foi respondida",
        f'"{event.title}" respondeu: {answer_text}', f"/events/{event.id}",
    )
    return row


def list_for_event(db: Session, event_id: int) -> list[QuestionRead]:
    _get_event(db, event_id)
    rows = db.execute(
        select(EventQuestion, User.name)
        .join(User, User.id == EventQuestion.user_id)
        .where(EventQuestion.event_id == event_id)
        .order_by(EventQuestion.id.desc())
    ).all()
    return [
        QuestionRead(
            id=q.id, user_id=q.user_id, asker_name=name, question=q.question,
            answer=q.answer, answered_at=q.answered_at, created_at=q.created_at,
        )
        for q, name in rows
    ]
