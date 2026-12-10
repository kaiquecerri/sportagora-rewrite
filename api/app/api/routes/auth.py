from datetime import timedelta
from typing import Annotated

from fastapi import (
    APIRouter,
    BackgroundTasks,
    Depends,
    HTTPException,
    Request,
    Response,
    status,
)
from fastapi.security import OAuth2PasswordRequestForm
from starlette.background import BackgroundTask

from app.api import cookies
from app.api.deps import DbSession
from app.api.errors import too_many_response
from app.core.exceptions import (
    EmailAlreadyRegisteredError,
    EmailNotVerifiedError,
    InvalidCredentialsError,
    InvalidTokenError,
    WeakPasswordError,
)
from app.schemas import (
    EmailIn,
    LinkToken,
    Message,
    ResetPasswordIn,
    Token,
    UserRegister,
)
from app.services import auth as auth_service
from app.services import email_templates as tpl
from app.services import sessions, throttle
from app.services import users as users_service
from app.services.auth import AccountJustLockedError
from app.services.mailer import send_email

router = APIRouter(prefix="/auth", tags=["auth"])

HOUR = timedelta(hours=1)
GENERIC_REGISTER = "Enviamos um link de confirmação para o seu e-mail. Abra-o para ativar a conta."
GENERIC_RESET = "Se existir uma conta com esse e-mail, enviamos um link para redefinir a senha."
GENERIC_RESEND = "Se existir uma conta aguardando confirmação com esse e-mail, enviamos um novo link."


def client_ip(request: Request) -> str:
    return request.client.host if request.client else "desconhecido"


def _hit(db, request: Request, key: str, *, limit: int, window: timedelta) -> None:
    """Limite por chamada; IPs em THROTTLE_EXEMPT_IPS não são contados."""
    if not throttle.is_exempt(client_ip(request)):
        throttle.hit(db, key, limit=limit, window=window)


@router.post("/register", response_model=Message, status_code=status.HTTP_202_ACCEPTED)
def register(data: UserRegister, request: Request, db: DbSession, background: BackgroundTasks):
    """Cria a conta (inativa até confirmar o e-mail).

    A resposta é a MESMA para e-mail novo ou já cadastrado: ninguém consegue descobrir quem tem conta.
    No caso já cadastrado, o dono do e-mail recebe um aviso.
    """
    _hit(db, request, throttle.key_for("register:ip", client_ip(request)), limit=10, window=HOUR)
    try:
        user = auth_service.register_user(db, data)
        mail = auth_service.verification_mail(db, user)
    except EmailAlreadyRegisteredError:
        existing = auth_service.db_user_by_email(db, data.email)
        mail = auth_service.already_registered_mail(db, existing)
    db.commit()
    background.add_task(send_email, mail)
    return Message(message=GENERIC_REGISTER)


@router.post("/verify-email", status_code=status.HTTP_204_NO_CONTENT)
def verify_email(data: LinkToken, request: Request, db: DbSession):
    _hit(db, request, throttle.key_for("link:ip", client_ip(request)), limit=30, window=HOUR)
    auth_service.verify_email(db, data.token)
    db.commit()
    return Response(status_code=status.HTTP_204_NO_CONTENT)


@router.post("/resend-verification", response_model=Message, status_code=status.HTTP_202_ACCEPTED)
def resend_verification(data: EmailIn, request: Request, db: DbSession, background: BackgroundTasks):
    _hit(db, request, throttle.key_for("resend:ip", client_ip(request)), limit=10, window=HOUR)
    _hit(db, request, throttle.key_for("resend:email", data.email), limit=3, window=HOUR)
    mail = auth_service.resend_verification_mail(db, data.email)
    db.commit()
    if mail:
        background.add_task(send_email, mail)
    return Message(message=GENERIC_RESEND)


@router.post("/token", response_model=Token)
def login(
    form: Annotated[OAuth2PasswordRequestForm, Depends()],
    request: Request,
    response: Response,
    db: DbSession,
    background: BackgroundTasks,
):
    try:
        user = auth_service.authenticate(db, form.username, form.password, client_ip(request))
    except AccountJustLockedError as exc:
        db.commit()
        # o aviso ao dono vai em segundo plano ATRELADO à resposta: o tempo é o mesmo exista a conta ou não
        task = None
        if exc.user is not None:
            mail = tpl.account_locked(exc.user.email, exc.user.name, exc.retry_after // 60)
            task = BackgroundTask(send_email, mail)
        return too_many_response(exc.retry_after, task)
    except InvalidCredentialsError:
        db.commit()  # o contador de falhas já foi gravado; garante que nada se perde
        raise HTTPException(
            status.HTTP_401_UNAUTHORIZED,
            detail="E-mail ou senha incorretos",
            headers={"WWW-Authenticate": "Bearer"},
        )
    except EmailNotVerifiedError:
        raise HTTPException(status.HTTP_403_FORBIDDEN, detail="Confirme seu e-mail antes de entrar")
    refresh = sessions.issue(db, user)
    db.commit()
    return Token(access_token=cookies.set_session(response, user, refresh))


@router.post("/refresh", response_model=Token)
def refresh(request: Request, response: Response, db: DbSession):
    """Renova a sessão a partir do cookie de refresh (rotação: o token usado deixa de valer)."""
    raw = request.cookies.get(cookies.REFRESH)
    try:
        if not raw:
            raise InvalidTokenError("Sem sessão")
        user, new_raw = sessions.rotate(db, raw)
    except InvalidTokenError:
        db.commit()  # grava a revogação da família, se houve reuso
        cookies.clear_session(response)
        raise HTTPException(status.HTTP_401_UNAUTHORIZED, detail="Sessão expirada. Entre novamente.")
    db.commit()
    return Token(access_token=cookies.set_session(response, user, new_raw))


@router.post("/logout", status_code=status.HTTP_204_NO_CONTENT)
def logout(request: Request, response: Response, db: DbSession):
    sessions.revoke(db, request.cookies.get(cookies.REFRESH))
    db.commit()
    cookies.clear_session(response)
    response.status_code = status.HTTP_204_NO_CONTENT
    return response


@router.post("/forgot-password", response_model=Message, status_code=status.HTTP_202_ACCEPTED)
def forgot_password(data: EmailIn, request: Request, db: DbSession, background: BackgroundTasks):
    _hit(db, request, throttle.key_for("forgot:ip", client_ip(request)), limit=10, window=HOUR)
    _hit(db, request, throttle.key_for("forgot:email", data.email), limit=3, window=HOUR)
    mail = auth_service.password_reset_mail(db, data.email)
    db.commit()
    if mail:
        background.add_task(send_email, mail)
    return Message(message=GENERIC_RESET)


@router.post("/reset-password", status_code=status.HTTP_204_NO_CONTENT)
def reset_password(data: ResetPasswordIn, request: Request, db: DbSession, background: BackgroundTasks):
    _hit(db, request, throttle.key_for("link:ip", client_ip(request)), limit=30, window=HOUR)
    try:
        mail = auth_service.reset_password(db, data.token, data.new_password)
    except WeakPasswordError as exc:
        db.rollback()  # o link só é consumido quando a senha nova é aceita
        raise HTTPException(status.HTTP_422_UNPROCESSABLE_CONTENT, detail=str(exc))
    db.commit()
    background.add_task(send_email, mail)
    return Response(status_code=status.HTTP_204_NO_CONTENT)


@router.post("/confirm-email-change", status_code=status.HTTP_204_NO_CONTENT)
def confirm_email_change(data: LinkToken, request: Request, db: DbSession, background: BackgroundTasks):
    _hit(db, request, throttle.key_for("link:ip", client_ip(request)), limit=30, window=HOUR)
    try:
        mail = users_service.confirm_email_change(db, data.token)
    except EmailAlreadyRegisteredError:
        raise HTTPException(status.HTTP_409_CONFLICT, detail="Esse e-mail já está em uso")
    db.commit()
    background.add_task(send_email, mail)
    return Response(status_code=status.HTTP_204_NO_CONTENT)
