from typing import Annotated

from fastapi import APIRouter, Depends, HTTPException, Query, Response, status

from app.api.deps import CurrentAdmin, DbSession, require_admin
from app.core.exceptions import (
    AdminSelfActionError,
    EmailAlreadyRegisteredError,
    EventNotFoundError,
    ExtraNotFoundError,
    PayoutNotAllowedError,
    PlaceNotFoundError,
    ReportNotFoundError,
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
    BatchResult,
    ReportBatch,
    SportSuggestionAction,
    SportSuggestionPage,
    UserBatch,
)
from app.schemas.audit import AuditPage, AuditRead
from app.schemas.event_extras import PhotoModeration, PhotoPage
from app.schemas.payout import (
    AdminBalancePage,
    PayoutCreate,
    PayoutPage,
    PayoutRead,
    PayoutStatus,
)
from app.schemas.place import PlaceAction, PlaceFilters, PlaceRead
from app.schemas.report import ReportAction, ReportFilters, ReportPage
from app.services import admin as admin_service
from app.services import audit, images, place_extras
from app.services import payouts as payouts_service
from app.services import places as places_service
from app.services import reports as reports_service
from app.services import sport_suggestions as suggestions_service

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
def create_user(data: AdminUserCreate, admin: CurrentAdmin, db: DbSession):
    try:
        user = admin_service.create_user(db, data)
    except EmailAlreadyRegisteredError:
        raise HTTPException(status.HTTP_409_CONFLICT, detail="E-mail já cadastrado")
    audit.record(db, admin, "user.create", "user", user.id)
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
    fields = sorted(k for k in data.model_dump(exclude_unset=True, exclude_none=True) if k != "password")
    if data.password:
        fields.append("password")
    audit.record(db, admin, "user.update", "user", user_id, "campos: " + ", ".join(fields))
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
    audit.record(db, admin, "user.delete", "user", user_id)
    db.commit()
    for path in old:
        images.delete(path)
    return Response(status_code=status.HTTP_204_NO_CONTENT)


@router.get("/events", response_model=AdminEventPage)
def list_events(filters: Annotated[AdminEventFilters, Query()], db: DbSession):
    items, total = admin_service.list_events(db, filters)
    return AdminEventPage(items=items, total=total, limit=filters.limit, offset=filters.offset)


@router.post("/events/{event_id}/restore", status_code=status.HTTP_204_NO_CONTENT)
def restore_event(event_id: int, admin: CurrentAdmin, db: DbSession):
    try:
        admin_service.restore_event(db, event_id)
    except EventNotFoundError:
        raise HTTPException(status.HTTP_404_NOT_FOUND, detail="Evento não encontrado")
    audit.record(db, admin, "event.restore", "event", event_id)
    db.commit()
    return Response(status_code=status.HTTP_204_NO_CONTENT)


# ---------- denúncias ----------
@router.get("/reports", response_model=ReportPage)
def list_reports(filters: Annotated[ReportFilters, Query()], db: DbSession):
    items, total = reports_service.list_reports(db, filters)
    return ReportPage(items=items, total=total, limit=filters.limit, offset=filters.offset)


@router.post("/reports/{report_id}", status_code=status.HTTP_204_NO_CONTENT)
def act_on_report(report_id: int, data: ReportAction, admin: CurrentAdmin, db: DbSession):
    try:
        reports_service.act(db, admin, report_id, data)
    except ReportNotFoundError:
        raise HTTPException(status.HTTP_404_NOT_FOUND, detail="Denúncia não encontrada")
    audit.record(db, admin, f"report.{data.action}", "report", report_id)
    db.commit()
    return Response(status_code=status.HTTP_204_NO_CONTENT)


@router.post("/reports-batch", response_model=BatchResult)
def act_on_reports_batch(data: ReportBatch, admin: CurrentAdmin, db: DbSession):
    """Aplica a mesma ação a várias denúncias; as que não existem voltam em `failed`."""
    done, failed = 0, []
    for report_id in dict.fromkeys(data.ids):
        try:
            with db.begin_nested():
                reports_service.act(db, admin, report_id, ReportAction(action=data.action))
        except ReportNotFoundError:
            failed.append(report_id)
            continue
        audit.record(db, admin, f"report.{data.action}", "report", report_id, "em lote")
        done += 1
    db.commit()
    return BatchResult(done=done, failed=failed)


@router.post("/users-batch", response_model=BatchResult)
def update_users_batch(data: UserBatch, admin: CurrentAdmin, db: DbSession):
    """Muda o status de várias contas de uma vez (nunca a sua própria)."""
    done, failed = 0, []
    for user_id in dict.fromkeys(data.ids):
        try:
            with db.begin_nested():
                admin_service.update_user(db, admin, user_id, AdminUserUpdate(status=data.status))
        except (UserNotFoundError, AdminSelfActionError):
            failed.append(user_id)
            continue
        audit.record(db, admin, "user.update", "user", user_id, f"status: {data.status.value} (em lote)")
        done += 1
    db.commit()
    return BatchResult(done=done, failed=failed)


@router.get("/audit", response_model=AuditPage)
def audit_log(db: DbSession, limit: int = Query(50, ge=1, le=100), offset: int = Query(0, ge=0, le=100_000)):
    rows, total = audit.list_logs(db, limit, offset)
    items = [
        AuditRead(
            id=log.id, actor_name=name, action=log.action, target_type=log.target_type,
            target_id=log.target_id, detail=log.detail, created_at=log.created_at,
        )
        for log, name in rows
    ]
    return AuditPage(items=items, total=total, limit=limit, offset=offset)


# ---------- locais (Pratique) ----------
@router.get("/places", response_model=list[PlaceRead])
def admin_list_places(filters: Annotated[PlaceFilters, Query()], db: DbSession):
    return places_service.list_places(db, filters)


@router.post("/places/{place_id}", status_code=status.HTTP_204_NO_CONTENT)
def admin_act_on_place(place_id: int, data: PlaceAction, admin: CurrentAdmin, db: DbSession):
    try:
        places_service.act(db, place_id, data.action)
    except PlaceNotFoundError:
        raise HTTPException(status.HTTP_404_NOT_FOUND, detail="Local não encontrado")
    audit.record(db, admin, f"place.{data.action}", "place", place_id)
    db.commit()
    return Response(status_code=status.HTTP_204_NO_CONTENT)


@router.get("/place-photos", response_model=PhotoPage)
def pending_place_photos(
    db: DbSession,
    limit: Annotated[int, Query(ge=1, le=100)] = 20,
    offset: Annotated[int, Query(ge=0)] = 0,
):
    """Fotos de locais retidas pelo robô, esperando um administrador."""
    items, total = place_extras.pending_for_admin(db, limit, offset)
    return PhotoPage(items=items, total=total, limit=limit, offset=offset)


@router.post("/place-photos/{photo_id}", status_code=status.HTTP_204_NO_CONTENT)
def moderate_place_photo(photo_id: int, data: PhotoModeration, admin: CurrentAdmin, db: DbSession):
    try:
        path = place_extras.moderate(db, photo_id, data.action)
    except ExtraNotFoundError:
        raise HTTPException(status.HTTP_404_NOT_FOUND, detail="Foto não encontrada")
    audit.record(db, admin, f"place_photo.{data.action}", "place_photo", photo_id)
    db.commit()
    images.delete(path)
    return Response(status_code=status.HTTP_204_NO_CONTENT)


# ---------- sugestões de esporte ----------
@router.get("/sport-suggestions", response_model=SportSuggestionPage)
def list_sport_suggestions(
    db: DbSession,
    limit: Annotated[int, Query(ge=1, le=100)] = 20,
    offset: Annotated[int, Query(ge=0)] = 0,
):
    items, total = suggestions_service.list_pending(db, limit, offset)
    return SportSuggestionPage(items=items, total=total, limit=limit, offset=offset)


@router.post("/sport-suggestions/{suggestion_id}", status_code=status.HTTP_204_NO_CONTENT)
def decide_sport_suggestion(suggestion_id: int, data: SportSuggestionAction, admin: CurrentAdmin, db: DbSession):
    try:
        suggestions_service.decide(db, suggestion_id, data.action)
    except ExtraNotFoundError:
        raise HTTPException(status.HTTP_404_NOT_FOUND, detail="Sugestão não encontrada")
    audit.record(db, admin, f"sport_suggestion.{data.action}", "sport_suggestion", suggestion_id)
    db.commit()
    return Response(status_code=status.HTTP_204_NO_CONTENT)


# ---------- repasses aos organizadores ----------
@router.get("/payouts", response_model=AdminBalancePage)
def payout_balances(
    db: DbSession,
    status: PayoutStatus | None = None,
    limit: Annotated[int, Query(ge=1, le=100)] = 20,
    offset: Annotated[int, Query(ge=0)] = 0,
):
    """Saldo por evento (a pagar, aguardando liberação, quitado ou com acerto pendente)."""
    items, total = payouts_service.admin_balances(db, status, limit, offset)
    return AdminBalancePage(items=items, total=total, limit=limit, offset=offset)


@router.get("/payouts/history", response_model=PayoutPage)
def payout_history(
    db: DbSession,
    limit: Annotated[int, Query(ge=1, le=100)] = 20,
    offset: Annotated[int, Query(ge=0)] = 0,
):
    items, total = payouts_service.history(db, limit, offset)
    return PayoutPage(items=items, total=total, limit=limit, offset=offset)


@router.post("/payouts", response_model=PayoutRead, status_code=status.HTTP_201_CREATED)
def register_payout(data: PayoutCreate, admin: CurrentAdmin, db: DbSession):
    """Registra um repasse que você já fez por Pix (o site não movimenta dinheiro)."""
    try:
        result = payouts_service.register_payout(db, admin, data)
    except EventNotFoundError:
        raise HTTPException(status.HTTP_404_NOT_FOUND, detail="Evento não encontrado")
    except PayoutNotAllowedError as exc:
        raise HTTPException(status.HTTP_409_CONFLICT, detail=str(exc))
    audit.record(db, admin, "payout.register", "event", data.event_id, f"R$ {data.amount}")
    db.commit()
    return result
