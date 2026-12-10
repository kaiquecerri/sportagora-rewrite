from fastapi import APIRouter, HTTPException, Response, status

from app.api.deps import CurrentUser, DbSession
from app.core.exceptions import SavedSearchLimitError, SavedSearchNotFoundError
from app.schemas import SavedSearchIn, SavedSearchRead
from app.services import saved_searches as saved_searches_service

router = APIRouter(tags=["saved-searches"])


@router.post("/users/me/saved-searches", response_model=SavedSearchRead, status_code=status.HTTP_201_CREATED)
def create_saved_search(data: SavedSearchIn, user: CurrentUser, db: DbSession):
    try:
        saved = saved_searches_service.create(db, user, data)
    except SavedSearchLimitError as exc:
        raise HTTPException(status.HTTP_409_CONFLICT, detail=str(exc))
    result = SavedSearchRead.model_validate(saved)
    db.commit()
    return result


@router.get("/users/me/saved-searches", response_model=list[SavedSearchRead])
def my_saved_searches(user: CurrentUser, db: DbSession):
    return saved_searches_service.list_mine(db, user)


@router.delete("/users/me/saved-searches/{saved_search_id}", status_code=status.HTTP_204_NO_CONTENT)
def delete_saved_search(saved_search_id: int, user: CurrentUser, db: DbSession):
    try:
        saved_searches_service.delete(db, user, saved_search_id)
    except SavedSearchNotFoundError:
        raise HTTPException(status.HTTP_404_NOT_FOUND, detail="Busca salva não encontrada")
    db.commit()
    return Response(status_code=status.HTTP_204_NO_CONTENT)
