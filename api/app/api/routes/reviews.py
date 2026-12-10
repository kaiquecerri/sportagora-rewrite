from fastapi import APIRouter, HTTPException, status

from app.api.deps import CurrentUser, DbSession
from app.core.exceptions import EventNotFoundError, ReviewNotAllowedError
from app.schemas.review import MyReview, ReviewIn, ReviewSummary
from app.services import reviews as reviews_service

router = APIRouter(prefix="/events/{event_id}", tags=["reviews"])

_NOT_FOUND = HTTPException(status.HTTP_404_NOT_FOUND, detail="Evento não encontrado")


@router.get("/reviews", response_model=ReviewSummary)
def list_reviews(event_id: int, db: DbSession):
    try:
        return reviews_service.summary(db, event_id)
    except EventNotFoundError:
        raise _NOT_FOUND


@router.get("/reviews/me", response_model=MyReview)
def my_review(event_id: int, user: CurrentUser, db: DbSession):
    try:
        return reviews_service.mine(db, user, event_id)
    except EventNotFoundError:
        raise _NOT_FOUND


@router.put("/reviews/me", status_code=status.HTTP_204_NO_CONTENT)
def save_review(event_id: int, data: ReviewIn, user: CurrentUser, db: DbSession):
    try:
        reviews_service.save(db, user, event_id, data)
    except EventNotFoundError:
        raise _NOT_FOUND
    except ReviewNotAllowedError as exc:
        raise HTTPException(status.HTTP_403_FORBIDDEN, detail=str(exc))
    db.commit()


@router.delete("/reviews/me", status_code=status.HTTP_204_NO_CONTENT)
def delete_review(event_id: int, user: CurrentUser, db: DbSession):
    reviews_service.delete(db, user, event_id)
    db.commit()
