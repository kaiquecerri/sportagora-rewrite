from fastapi import APIRouter, HTTPException, status

from app.api.deps import CurrentUser, DbSession
from app.core.exceptions import (
    PaymentNotAllowedError,
    PaymentProviderError,
    PlanNotFoundError,
)
from app.schemas import MyPlan, PaymentCheckout, PlanCheckoutIn, PlanRead
from app.services import payments as payments_service
from app.services import plans as plans_service

router = APIRouter(tags=["plans"])


def _read(plan: plans_service.Plan) -> PlanRead:
    return PlanRead(
        code=plan.code, name=plan.name, price=str(plan.price), max_events=plan.max_events, days=plans_service.DAYS
    )


@router.get("/plans", response_model=list[PlanRead])
def list_plans():
    return [_read(p) for p in plans_service.PLANS.values()]


@router.get("/users/me/plan", response_model=MyPlan)
def my_plan(user: CurrentUser, db: DbSession):
    plan = plans_service.effective_plan(user)
    return MyPlan(
        plan=_read(plan),
        expires_at=user.plan_expires_at if plan.code != "gratis" else None,
        active_events=plans_service.active_events(db, user),
    )


@router.post("/users/me/plan/checkout", response_model=PaymentCheckout)
def plan_checkout(data: PlanCheckoutIn, user: CurrentUser, db: DbSession):
    try:
        payment = plans_service.start_plan_payment(db, user, data.plan)
    except PlanNotFoundError as exc:
        raise HTTPException(status.HTTP_404_NOT_FOUND, detail=str(exc))
    except PaymentProviderError as exc:
        db.rollback()
        raise HTTPException(status.HTTP_502_BAD_GATEWAY, detail=str(exc))
    result = PaymentCheckout(payment_id=payment.id, checkout_url=payment.checkout_url)
    db.commit()
    return result


@router.post("/users/me/plan/sync", response_model=MyPlan)
def plan_sync(payment_id: str, user: CurrentUser, db: DbSession):
    """Ao voltar do checkout: confirma com o provedor e ativa o plano."""
    try:
        payments_service.sync_plan_payment(db, user, payment_id)
    except PaymentNotAllowedError as exc:
        db.rollback()
        raise HTTPException(status.HTTP_409_CONFLICT, detail=str(exc))
    except PaymentProviderError as exc:
        db.rollback()
        raise HTTPException(status.HTTP_502_BAD_GATEWAY, detail=str(exc))
    db.commit()
    return my_plan(user, db)
