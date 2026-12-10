from fastapi import APIRouter, HTTPException, status

from app.api.deps import CurrentUser, DbSession
from app.core.exceptions import (
    EventNotFoundError,
    NotEventOwnerError,
    QuestionAlreadyAnsweredError,
    QuestionNotFoundError,
)
from app.schemas import AnswerIn, QuestionIn, QuestionRead
from app.services import event_questions as questions_service

router = APIRouter(tags=["event-questions"])


@router.get("/events/{event_id}/questions", response_model=list[QuestionRead])
def list_questions(event_id: int, db: DbSession):
    try:
        return questions_service.list_for_event(db, event_id)
    except EventNotFoundError:
        raise HTTPException(status.HTTP_404_NOT_FOUND, detail="Evento não encontrado")


@router.post("/events/{event_id}/questions", response_model=QuestionRead, status_code=status.HTTP_201_CREATED)
def ask_question(event_id: int, data: QuestionIn, user: CurrentUser, db: DbSession):
    try:
        row = questions_service.ask(db, user, event_id, data.question)
    except EventNotFoundError:
        raise HTTPException(status.HTTP_404_NOT_FOUND, detail="Evento não encontrado")
    result = questions_service.to_read(db, row)
    db.commit()
    return result


@router.put("/questions/{question_id}/answer", response_model=QuestionRead)
def answer_question(question_id: int, data: AnswerIn, user: CurrentUser, db: DbSession):
    try:
        row = questions_service.answer(db, user, question_id, data.answer)
    except QuestionNotFoundError:
        raise HTTPException(status.HTTP_404_NOT_FOUND, detail="Pergunta não encontrada")
    except NotEventOwnerError as exc:
        raise HTTPException(status.HTTP_403_FORBIDDEN, detail=str(exc))
    except QuestionAlreadyAnsweredError as exc:
        raise HTTPException(status.HTTP_409_CONFLICT, detail=str(exc))
    result = questions_service.to_read(db, row)
    db.commit()
    return result
