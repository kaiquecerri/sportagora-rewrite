from fastapi import APIRouter, HTTPException, Response, status

from app.api.deps import CurrentUser, DbSession
from app.core.exceptions import UserNotFoundError
from app.schemas import OrganizerRead
from app.services import follows as follows_service

router = APIRouter(tags=["follows"])


@router.get("/organizers/{organizer_id}", response_model=OrganizerRead)
def get_organizer(organizer_id: int, db: DbSession):
    try:
        organizer = follows_service.get_organizer(db, organizer_id)
    except UserNotFoundError:
        raise HTTPException(status.HTTP_404_NOT_FOUND, detail="Organizador não encontrado")
    return OrganizerRead(id=organizer.id, name=organizer.name)


@router.get("/organizers/{organizer_id}/follow")
def get_follow_status(organizer_id: int, user: CurrentUser, db: DbSession):
    return {"following": follows_service.is_following(db, user.id, organizer_id)}


@router.put("/organizers/{organizer_id}/follow", status_code=status.HTTP_204_NO_CONTENT)
def follow_organizer(organizer_id: int, user: CurrentUser, db: DbSession):
    try:
        follows_service.follow(db, user, organizer_id)
    except UserNotFoundError:
        raise HTTPException(status.HTTP_404_NOT_FOUND, detail="Organizador não encontrado")
    db.commit()
    return Response(status_code=status.HTTP_204_NO_CONTENT)


@router.delete("/organizers/{organizer_id}/follow", status_code=status.HTTP_204_NO_CONTENT)
def unfollow_organizer(organizer_id: int, user: CurrentUser, db: DbSession):
    follows_service.unfollow(db, user, organizer_id)
    db.commit()
    return Response(status_code=status.HTTP_204_NO_CONTENT)


@router.get("/users/me/following", response_model=list[OrganizerRead])
def my_following(user: CurrentUser, db: DbSession):
    return [OrganizerRead(id=o.id, name=o.name, following=True) for o in follows_service.my_follows(db, user)]
