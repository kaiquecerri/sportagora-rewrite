from fastapi import APIRouter, Response, status

from app.api.deps import CurrentUser, DbSession
from app.schemas.notification import NotificationList, NotificationRead
from app.services import notifications as notifications_service

router = APIRouter(prefix="/users/me/notifications", tags=["notifications"])


@router.get("", response_model=NotificationList)
def list_notifications(user: CurrentUser, db: DbSession):
    items = notifications_service.list_for_user(db, user)
    return NotificationList(
        items=[NotificationRead.model_validate(n) for n in items],
        unread=notifications_service.unread_count(db, user),
    )


@router.post("/read", status_code=status.HTTP_204_NO_CONTENT)
def read_all(user: CurrentUser, db: DbSession):
    notifications_service.mark_read(db, user)
    db.commit()
    return Response(status_code=status.HTTP_204_NO_CONTENT)


@router.post("/{notification_id}/read", status_code=status.HTTP_204_NO_CONTENT)
def read_one(notification_id: int, user: CurrentUser, db: DbSession):
    notifications_service.mark_read(db, user, notification_id)
    db.commit()
    return Response(status_code=status.HTTP_204_NO_CONTENT)
