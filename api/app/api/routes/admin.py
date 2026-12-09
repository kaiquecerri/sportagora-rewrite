from typing import Annotated

from fastapi import APIRouter, Depends, HTTPException, Query, Response, status

from app.api.deps import CurrentAdmin, DbSession, require_admin
from app.core.exceptions import (
    AdminSelfActionError,
    EmailAlreadyRegisteredError,
    EventNotFoundError,
    UserNotFoundError,
    WeakPasswordError,
)
from app.schemas.admin import (
    AdminEventFilters,
    AdminEventPage,
    AdminStats,
    AdminUserCreate,
    AdminUserFilters,
    AdminUserPage,
    AdminUserRead,
    AdminUserUpdate,
)
from app.services import admin as admin_service
from app.services import images

# Tudo aqui exige administrador (a dependência vale para o router inteiro).
router = APIRouter(prefix="/admin", tags=["admin"], dependencies=[Depends(require_admin)])

USER_NOT_FOUND = HTTPException(status.HTTP_404_NOT_FOUND, detail="Usuário não encontrado")


@router.get("/stats", response_model=AdminStats)
def stats(db: DbSession):
    return admin_service.stats(db)


@router.get("/users", response_model=AdminUserPage)
def list_users(filters: Annotated[AdminUserFilters, Query()], db: DbSession):
    items, total = admin_service.list_users(db, filters)
    return AdminUserPage(items=items, total=total, limit=filters.limit, offset=filters.offset)


@router.get("/users/{user_id}", response_model=AdminUserRead)
def read_user(user_id: int, db: DbSession):
    try:
        return admin_service.user_detail(db, admin_service.get_user(db, user_id))
    except UserNotFoundError:
        raise USER_NOT_FOUND


@router.post("/users", response_model=AdminUserRead, status_code=status.HTTP_201_CREATED)
def create_user(data: AdminUserCreate, db: DbSession):
    try:
        user = admin_service.create_user(db, data)
    except EmailAlreadyRegisteredError:
        raise HTTPException(status.HTTP_409_CONFLICT, detail="E-mail já cadastrado")
    db.commit()
    return admin_service.user_detail(db, user)


@router.patch("/users/{user_id}", response_model=AdminUserRead)
def update_user(user_id: int, data: AdminUserUpdate, admin: CurrentAdmin, db: DbSession):
    try:
        user = admin_service.update_user(db, admin, user_id, data)
    except UserNotFoundError:
        raise USER_NOT_FOUND
    except EmailAlreadyRegisteredError:
        raise HTTPException(status.HTTP_409_CONFLICT, detail="E-mail já cadastrado")
    except AdminSelfActionError as exc:
        raise HTTPException(status.HTTP_409_CONFLICT, detail=str(exc))
    except WeakPasswordError as exc:
        raise HTTPException(status.HTTP_422_UNPROCESSABLE_CONTENT, detail=str(exc))
    db.commit()
    return admin_service.user_detail(db, user)


@router.delete("/users/{user_id}", status_code=status.HTTP_204_NO_CONTENT)
def delete_user(user_id: int, admin: CurrentAdmin, db: DbSession):
    try:
        old = admin_service.delete_user(db, admin, user_id)
    except UserNotFoundError:
        raise USER_NOT_FOUND
    except AdminSelfActionError as exc:
        raise HTTPException(status.HTTP_409_CONFLICT, detail=str(exc))
    db.commit()
    for path in old:
        images.delete(path)
    return Response(status_code=status.HTTP_204_NO_CONTENT)


@router.get("/events", response_model=AdminEventPage)
def list_events(filters: Annotated[AdminEventFilters, Query()], db: DbSession):
    items, total = admin_service.list_events(db, filters)
    return AdminEventPage(items=items, total=total, limit=filters.limit, offset=filters.offset)


@router.post("/events/{event_id}/restore", status_code=status.HTTP_204_NO_CONTENT)
def restore_event(event_id: int, db: DbSession):
    try:
        admin_service.restore_event(db, event_id)
    except EventNotFoundError:
        raise HTTPException(status.HTTP_404_NOT_FOUND, detail="Evento não encontrado")
    db.commit()
    return Response(status_code=status.HTTP_204_NO_CONTENT)
