from fastapi import APIRouter, HTTPException, Response, status

from app.api.deps import CurrentUser, DbSession
from app.core.exceptions import (
    PaymentProviderError,
    RegistrationNotCancellableError,
    RegistrationNotFoundError,
)
from app.schemas import RegistrationRead
from app.services import tickets as tickets_service

router = APIRouter(tags=["registrations"])


@router.get("/users/me/registrations", response_model=list[RegistrationRead])
def my_registrations(user: CurrentUser, db: DbSession):
    rows = tickets_service.list_user_registrations(db, user)
    return [RegistrationRead.build(*row) for row in rows]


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
