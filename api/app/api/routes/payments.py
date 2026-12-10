import hmac

from fastapi import APIRouter, HTTPException, Request, Response, status

from app.api.deps import CurrentUser, DbSession
from app.core.config import settings
from app.core.exceptions import (
    PaymentNotAllowedError,
    PaymentProviderError,
    RegistrationNotCancellableError,
    RegistrationNotFoundError,
)
from app.schemas import PaymentCheckout, RegistrationRead
from app.services import payments as payments_service
from app.services import tickets as tickets_service

router = APIRouter(tags=["payments"])


def _http(exc: Exception) -> HTTPException:
    if isinstance(exc, RegistrationNotFoundError):
        return HTTPException(status.HTTP_404_NOT_FOUND, detail=str(exc))
    if isinstance(exc, PaymentProviderError):
        return HTTPException(status.HTTP_502_BAD_GATEWAY, detail=str(exc))
    return HTTPException(status.HTTP_409_CONFLICT, detail=str(exc))


@router.post("/registrations/{registration_id}/payment", response_model=PaymentCheckout)
def start_payment(registration_id: int, user: CurrentUser, db: DbSession):
    try:
        payment = payments_service.start_payment(db, user, registration_id)
    except (RegistrationNotFoundError, PaymentNotAllowedError, PaymentProviderError) as exc:
        db.rollback()
        raise _http(exc)
    if payment is None:
        result = PaymentCheckout(paid=True)
    else:
        result = PaymentCheckout(payment_id=payment.id, checkout_url=payment.checkout_url)
    db.commit()
    return result


@router.post("/registrations/{registration_id}/payment/sync", response_model=RegistrationRead)
def sync_payment(registration_id: int, user: CurrentUser, db: DbSession):
    """Ao voltar do checkout: confirma com o provedor (não confia no que o navegador diz)."""
    try:
        payments_service.sync_from_provider(db, user, registration_id)
    except (RegistrationNotFoundError, PaymentNotAllowedError, PaymentProviderError) as exc:
        db.rollback()
        raise _http(exc)
    rows = [r for r in tickets_service.list_user_registrations(db, user) if r[0].id == registration_id]
    if not rows:
        raise HTTPException(status.HTTP_404_NOT_FOUND, detail="Inscrição não encontrada")
    result = RegistrationRead.build(*rows[0])
    db.commit()
    return result


@router.post("/payments/{payment_id}/simulate", status_code=status.HTTP_204_NO_CONTENT)
def simulate(payment_id: int, user: CurrentUser, db: DbSession):
    """Só existe com PAYMENT_PROVIDER=fake (desenvolvimento): aprova o pagamento de mentira."""
    try:
        payments_service.simulate_approval(db, user, payment_id)
    except (RegistrationNotFoundError, PaymentNotAllowedError) as exc:
        db.rollback()
        raise _http(exc)
    db.commit()
    return Response(status_code=status.HTTP_204_NO_CONTENT)


@router.post("/registrations/{registration_id}/refund", status_code=status.HTTP_204_NO_CONTENT)
def refund(registration_id: int, user: CurrentUser, db: DbSession):
    """Estorno pelo organizador do evento ou administrador (o participante usa DELETE /registrations/{id})."""
    try:
        payments_service.refund_registration(db, user, registration_id)
    except (RegistrationNotFoundError, RegistrationNotCancellableError, PaymentProviderError) as exc:
        db.rollback()
        raise _http(exc)
    db.commit()
    return Response(status_code=status.HTTP_204_NO_CONTENT)


@router.post("/payments/webhook")
async def webhook(request: Request, db: DbSession, token: str = ""):
    """Aviso do provedor. O corpo NÃO é confiado: só serve para saber qual pagamento consultar."""
    if not hmac.compare_digest(token, settings.payment_webhook_token):
        raise HTTPException(status.HTTP_401_UNAUTHORIZED, detail="Token inválido")
    params = request.query_params
    try:
        body = await request.json()
    except ValueError:
        body = {}
    kind = params.get("type") or params.get("topic") or body.get("type") or body.get("topic")
    pid = params.get("data.id") or params.get("id") or (body.get("data") or {}).get("id")
    if kind == "order" and pid:
        try:
            payments_service.handle_webhook(db, str(pid))
        except PaymentProviderError:
            db.rollback()
            raise HTTPException(status.HTTP_503_SERVICE_UNAVAILABLE, detail="Tente novamente")  # o provedor reenvia
        db.commit()
    return {"ok": True}
