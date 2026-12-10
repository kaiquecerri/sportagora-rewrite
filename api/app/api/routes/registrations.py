from fastapi import APIRouter, HTTPException, Response, status

from app.api.deps import CurrentUser, DbSession
from app.core.exceptions import (
    PaymentProviderError,
    RegistrationNotCancellableError,
    RegistrationNotFoundError,
    TransferNotAllowedError,
)
from app.schemas import RegistrationRead, TransferIn
from app.services import tickets as tickets_service

router = APIRouter(tags=["registrations"])


@router.get("/users/me/registrations", response_model=list[RegistrationRead])
def my_registrations(user: CurrentUser, db: DbSession):
    rows = tickets_service.list_user_registrations(db, user)
    return [RegistrationRead.build(*row) for row in rows]


@router.post("/registrations/{registration_id}/transfer", response_model=RegistrationRead)
def transfer_registration(registration_id: int, data: TransferIn, user: CurrentUser, db: DbSession):
    """Passa um ingresso pago para outra pessoa (que já precisa ter conta no Sport Agora)."""
    try:
        registration, ticket, event = tickets_service.transfer_registration(db, user, registration_id, data.to_email)
    except RegistrationNotFoundError:
        raise HTTPException(status.HTTP_404_NOT_FOUND, detail="Inscrição não encontrada")
    except TransferNotAllowedError as exc:
        raise HTTPException(status.HTTP_409_CONFLICT, detail=str(exc))
    result = RegistrationRead.build(registration, ticket, event)
    db.commit()
    return result


@router.delete("/registrations/{registration_id}", status_code=status.HTTP_204_NO_CONTENT)
def cancel_registration(registration_id: int, user: CurrentUser, db: DbSession):
    try:
        tickets_service.cancel_registration(db, user, registration_id)
    except RegistrationNotFoundError:
        raise HTTPException(status.HTTP_404_NOT_FOUND, detail="Inscrição não encontrada")
    except RegistrationNotCancellableError as exc:
        raise HTTPException(status.HTTP_409_CONFLICT, detail=str(exc))
    except PaymentProviderError as exc:
        db.rollback()
        raise HTTPException(status.HTTP_502_BAD_GATEWAY, detail=str(exc))
    db.commit()
    return Response(status_code=status.HTTP_204_NO_CONTENT)
