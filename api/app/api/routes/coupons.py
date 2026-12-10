from fastapi import APIRouter, HTTPException, Response, status

from app.api.deps import CurrentOrganizer, CurrentUser, DbSession
from app.core.exceptions import (
    CouponExistsError,
    CouponNotFoundError,
    EventNotFoundError,
    InvalidCouponError,
    NotEventOwnerError,
    RegistrationNotFoundError,
)
from app.schemas.coupon import CouponApply, CouponCreate, CouponQuote, CouponRead
from app.services import coupons as coupons_service

router = APIRouter(tags=["coupons"])

_FORBIDDEN = HTTPException(status.HTTP_403_FORBIDDEN, detail="Você não pode alterar este evento")


@router.get("/events/{event_id}/coupons", response_model=list[CouponRead])
def list_coupons(event_id: int, user: CurrentOrganizer, db: DbSession):
    try:
        return coupons_service.list_for_event(db, user, event_id)
    except EventNotFoundError:
        raise HTTPException(status.HTTP_404_NOT_FOUND, detail="Evento não encontrado")
    except NotEventOwnerError:
        raise _FORBIDDEN


@router.post("/events/{event_id}/coupons", response_model=CouponRead, status_code=status.HTTP_201_CREATED)
def create_coupon(event_id: int, data: CouponCreate, user: CurrentOrganizer, db: DbSession):
    try:
        result = coupons_service.create(db, user, event_id, data)
    except EventNotFoundError:
        raise HTTPException(status.HTTP_404_NOT_FOUND, detail="Evento não encontrado")
    except NotEventOwnerError:
        raise _FORBIDDEN
    except CouponExistsError as exc:
        raise HTTPException(status.HTTP_409_CONFLICT, detail=str(exc))
    db.commit()
    return result


@router.delete("/coupons/{coupon_id}", status_code=status.HTTP_204_NO_CONTENT)
def deactivate_coupon(coupon_id: int, user: CurrentOrganizer, db: DbSession):
    try:
        coupons_service.deactivate(db, user, coupon_id)
    except (CouponNotFoundError, EventNotFoundError):
        raise HTTPException(status.HTTP_404_NOT_FOUND, detail="Cupom não encontrado")
    except NotEventOwnerError:
        raise _FORBIDDEN
    db.commit()
    return Response(status_code=status.HTTP_204_NO_CONTENT)


@router.put("/registrations/{registration_id}/coupon", response_model=CouponQuote)
def apply_coupon(registration_id: int, data: CouponApply, user: CurrentUser, db: DbSession):
    try:
        quote = coupons_service.apply(db, user, registration_id, data.code)
    except RegistrationNotFoundError as exc:
        raise HTTPException(status.HTTP_404_NOT_FOUND, detail=str(exc))
    except InvalidCouponError as exc:
        raise HTTPException(status.HTTP_409_CONFLICT, detail=str(exc))
    db.commit()
    return quote


@router.delete("/registrations/{registration_id}/coupon", status_code=status.HTTP_204_NO_CONTENT)
def remove_coupon(registration_id: int, user: CurrentUser, db: DbSession):
    try:
        coupons_service.remove(db, user, registration_id)
    except RegistrationNotFoundError as exc:
        raise HTTPException(status.HTTP_404_NOT_FOUND, detail=str(exc))
    db.commit()
    return Response(status_code=status.HTTP_204_NO_CONTENT)
