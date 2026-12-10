from typing import Literal

from fastapi import (
    APIRouter,
    BackgroundTasks,
    HTTPException,
    Response,
    UploadFile,
    status,
)
from fastapi.responses import JSONResponse

from app.api import cookies
from app.api.deps import CurrentOrganizer, CurrentUser, DbSession
from app.core.exceptions import (
    ImageTooLargeError,
    InvalidCredentialsError,
    InvalidImageError,
    LastAdminError,
    WeakPasswordError,
)
from app.models import PermissionType
from app.schemas import (
    AccountDelete,
    Dashboard,
    EmailChangeIn,
    EventRead,
    Message,
    PasswordChange,
    UserRead,
    UserUpdate,
)
from app.schemas.payout import MyPayouts, PixIn
from app.services import dashboard as dashboard_service
from app.services import events as events_service
from app.services import images, media, sessions
from app.services import payouts as payouts_service
from app.services import users as users_service
from app.services.mailer import send_email

router = APIRouter(prefix="/users", tags=["users"])

ImageField = Literal["icon", "banner"]


@router.get("/me", response_model=UserRead)
def read_me(user: CurrentUser):
    return user


@router.get("/me/events", response_model=list[EventRead])
def my_events(user: CurrentUser, db: DbSession):
    """Eventos criados por mim (ativos, passados e futuros)."""
    return events_service.list_user_events(db, user.id)


@router.get("/me/payouts", response_model=MyPayouts)
def my_payouts(user: CurrentOrganizer, db: DbSession):
    """Quanto cada evento rendeu, a comissão, o que já foi repassado e o que falta."""
    return payouts_service.my_payouts(db, user)


@router.put("/me/pix", status_code=status.HTTP_204_NO_CONTENT)
def set_pix(data: PixIn, user: CurrentOrganizer, db: DbSession):
    payouts_service.set_pix_key(db, user, data.pix_key)
    db.commit()


@router.get("/me/dashboard", response_model=Dashboard)
def my_dashboard(user: CurrentOrganizer, db: DbSession):
    """Resumo dos meus eventos: inscrições, presença, receita e fila de espera."""
    return dashboard_service.organizer_dashboard(db, user)


@router.patch("/me", response_model=UserRead)
def update_me(data: UserUpdate, user: CurrentUser, db: DbSession):
    users_service.update_profile(db, user, data)
    db.commit()
    return user


@router.post("/me/password", status_code=status.HTTP_204_NO_CONTENT)
def change_my_password(
    data: PasswordChange, user: CurrentUser, db: DbSession, background: BackgroundTasks, response: Response
):
    try:
        mail = users_service.change_password(db, user, data.current_password, data.new_password)
    except InvalidCredentialsError:
        db.commit()  # grava a falha contada
        raise HTTPException(status.HTTP_400_BAD_REQUEST, detail="Senha atual incorreta")
    except WeakPasswordError as exc:
        raise HTTPException(status.HTTP_422_UNPROCESSABLE_CONTENT, detail=str(exc))
    # as outras sessões caíram (password_changed_at); esta continua com tokens novos
    refresh = sessions.issue(db, user)
    db.commit()
    cookies.set_session(response, user, refresh)
    background.add_task(send_email, mail)
    response.status_code = status.HTTP_204_NO_CONTENT
    return response


@router.get("/me/export")
def export_my_data(user: CurrentUser, db: DbSession):
    return JSONResponse(
        users_service.export_data(db, user),
        headers={"Content-Disposition": 'attachment; filename="meus-dados-sportagora.json"'},
    )


@router.post("/me/delete", status_code=status.HTTP_204_NO_CONTENT)
def delete_my_account(data: AccountDelete, user: CurrentUser, db: DbSession):
    try:
        old = users_service.delete_own_account(db, user, data.password)
    except InvalidCredentialsError:
        db.commit()  # grava a falha contada
        raise HTTPException(status.HTTP_400_BAD_REQUEST, detail="Senha incorreta")
    except LastAdminError as exc:
        raise HTTPException(status.HTTP_409_CONFLICT, detail=str(exc))
    db.commit()
    for path in old:
        images.delete(path)
    return Response(status_code=status.HTTP_204_NO_CONTENT)


@router.post("/me/email", response_model=Message, status_code=status.HTTP_202_ACCEPTED)
def request_email_change(data: EmailChangeIn, user: CurrentUser, db: DbSession, background: BackgroundTasks):
    """Pede a troca de e-mail: confirma a senha e manda um link para o endereço novo."""
    try:
        mails = users_service.start_email_change(db, user, data.new_email, data.current_password)
    except InvalidCredentialsError:
        db.commit()
        raise HTTPException(status.HTTP_400_BAD_REQUEST, detail="Senha atual incorreta")
    db.commit()
    for mail in mails:
        background.add_task(send_email, mail)
    return Message(message="Se o endereço estiver disponível, enviamos um link de confirmação para ele.")


@router.post("/me/organizer", response_model=UserRead)
def become_organizer(user: CurrentUser, db: DbSession):
    """Vira organizador com um clique (por enquanto sem pagamento). Admin e organizador não mudam."""
    if user.permission == PermissionType.COMUM:
        user.permission = PermissionType.ORGANIZADOR
        db.commit()
    return user


@router.put("/me/{field}", response_model=UserRead)
def upload_my_image(field: ImageField, file: UploadFile, user: CurrentUser, db: DbSession):
    """Troca a foto de perfil (`icon`) ou o banner (`banner`) do usuário logado."""
    try:
        old = media.set_user_image(db, user, field, images.read_limited(file.file))
    except ImageTooLargeError as exc:
        raise HTTPException(413, detail=str(exc))
    except InvalidImageError as exc:
        raise HTTPException(415, detail=str(exc))
    db.commit()
    images.delete(old)
    return user


@router.delete("/me/{field}", response_model=UserRead)
def remove_my_image(field: ImageField, user: CurrentUser, db: DbSession):
    old = media.clear_user_image(db, user, field)
    db.commit()
    images.delete(old)
    return user


