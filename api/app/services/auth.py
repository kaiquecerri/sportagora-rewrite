from datetime import UTC, datetime, timedelta

from sqlalchemy import select, text, update
from sqlalchemy.exc import IntegrityError
from sqlalchemy.orm import Session

from app.core.config import settings
from app.core.exceptions import (
    EmailAlreadyRegisteredError,
    EmailNotVerifiedError,
    InvalidCredentialsError,
    InvalidLinkError,
    TooManyAttemptsError,
    WeakPasswordError,
)
from app.core.passwords import check_strength
from app.core.security import (
    hash_link_token,
    hash_password,
    new_link_token,
    verify_password,
)
from app.models import AccountStatus, AuthToken, TokenPurpose, User
from app.schemas import UserCreate
from app.services import email_templates as tpl
from app.services import throttle
from app.services.mailer import Mail

# Hash válido usado só para gastar o mesmo tempo quando o e-mail não existe.
DUMMY_PASSWORD_HASH = hash_password("senha-falsa-so-para-igualar-o-tempo")


class AccountJustLockedError(TooManyAttemptsError, InvalidCredentialsError):
    """A tentativa errada atingiu o limite e bloqueou o e-mail. `user` é None se a conta não existe."""

    def __init__(self, user: User | None, retry_after: int):
        TooManyAttemptsError.__init__(self, retry_after)
        self.user = user


def _link(path: str, token: str) -> str:
    return f"{settings.frontend_url.rstrip('/')}/{path}?token={token}"


def register_user(db: Session, data: UserCreate) -> User:
    user_exists = db.scalar(select(User).where(User.email == data.email))
    if user_exists is not None:
        raise EmailAlreadyRegisteredError("E-mail já cadastrado")

    user = User(
        name=data.name,
        email=data.email,
        password_hash=hash_password(data.password),
        birth_date=data.birth_date,
        status=AccountStatus.ATIVADA,
        # o aceite dos Termos é validado no schema de cadastro; guardamos quando e qual versão
        terms_accepted_at=datetime.now(UTC) if getattr(data, "accept_terms", False) else None,
        terms_version=settings.terms_version if getattr(data, "accept_terms", False) else None,
        # email_verified_at fica vazio: a conta só entra depois de confirmar o e-mail
    )

    try:
        with db.begin_nested():
            db.add(user)
            db.flush()
    except IntegrityError as exc:
        if "uq_users_email" in str(exc.orig):
            raise EmailAlreadyRegisteredError("E-mail já cadastrado") from exc
        raise

    from app.services import referrals

    referrals.record_signup(db, getattr(data, "referral_code", None), user)
    db.flush()
    return user


def db_user_by_email(db: Session, email: str) -> User:
    return db.scalars(select(User).where(User.email == email)).one()


# ---------- tokens de uso único (links por e-mail) ----------
def issue_token(db: Session, user: User, purpose: TokenPurpose, minutes: int, new_email: str | None = None) -> str:
    """Cria um token novo e invalida os anteriores do mesmo tipo (só o último link vale)."""
    db.execute(
        update(AuthToken)
        .where(AuthToken.user_id == user.id, AuthToken.purpose == purpose, AuthToken.used_at.is_(None))
        .values(used_at=datetime.now(UTC))
    )
    token, token_hash = new_link_token()
    db.add(
        AuthToken(
            user_id=user.id,
            purpose=purpose,
            token_hash=token_hash,
            new_email=new_email,
            expires_at=datetime.now(UTC) + timedelta(minutes=minutes),
        )
    )
    db.flush()
    return token


def consume_token(db: Session, token: str, purpose: TokenPurpose) -> tuple[int, str | None]:
    """Usa o token (uma única vez, mesmo com dois cliques simultâneos). Devolve (user_id, new_email)."""
    row = db.execute(
        text("""
            UPDATE auth_tokens SET used_at = now()
            WHERE token_hash = :h AND purpose = :p AND used_at IS NULL AND expires_at > now()
            RETURNING user_id, new_email
        """),
        {"h": hash_link_token(token), "p": purpose.value},
    ).first()
    if row is None:
        raise InvalidLinkError("Link inválido ou expirado")
    return row.user_id, row.new_email


def purge_old_tokens(db: Session) -> None:
    db.execute(
        text("DELETE FROM auth_tokens WHERE expires_at < now() - interval '7 days'")
    )


# ---------- verificação de e-mail ----------
def verification_mail(db: Session, user: User) -> Mail:
    token = issue_token(db, user, TokenPurpose.VERIFY_EMAIL, settings.verify_token_minutes)
    return tpl.verify_email(user.email, user.name, _link("verify-email", token), settings.verify_token_minutes // 60)


def already_registered_mail(db: Session, user: User) -> Mail:
    token = issue_token(db, user, TokenPurpose.RESET_PASSWORD, settings.reset_token_minutes)
    return tpl.already_registered(user.email, user.name, _link("reset-password", token))


def verify_email(db: Session, token: str) -> None:
    user_id, _ = consume_token(db, token, TokenPurpose.VERIFY_EMAIL)
    user = db.get(User, user_id)
    if user is not None and user.email_verified_at is None:
        user.email_verified_at = datetime.now(UTC)
        db.flush()


def resend_verification_mail(db: Session, email: str) -> Mail | None:
    user = db.scalar(select(User).where(User.email == email))
    if user is None or user.email_verified_at is not None or user.status is not AccountStatus.ATIVADA:
        return None
    return verification_mail(db, user)


# ---------- login ----------
def authenticate(db: Session, email: str, password: str, ip: str = "desconhecido") -> User:
    email = email.strip().lower()
    acct_key = throttle.key_for("login:acct", email)
    ip_key = throttle.key_for("login:ip", ip)
    # bloqueado = nem confere a senha (e a resposta é igual exista a conta ou não)
    exempt = throttle.is_exempt(ip)
    if not exempt:
        throttle.ensure_not_blocked(db, acct_key, ip_key)

    user = db.scalar(select(User).where(User.email == email))
    if user is None:
        # EVITAR DE DESCOBRIR QUE A CONTA NÃO EXISTE PELO TEMPO DE RESPOSTA
        verify_password(password, DUMMY_PASSWORD_HASH)
        password_is_correct = False
    else:
        password_is_correct = verify_password(password, user.password_hash)

    if not password_is_correct or user is None or user.status is not AccountStatus.ATIVADA:
        if exempt:
            raise InvalidCredentialsError("E-mail ou senha incorretos")
        window = timedelta(minutes=settings.login_block_minutes)
        block = timedelta(minutes=settings.login_block_minutes)
        locked = throttle.register_failure(
            db, acct_key, max_attempts=settings.login_max_attempts, window=window, block_for=block
        )
        throttle.register_failure(
            db, ip_key, max_attempts=settings.login_ip_max_attempts, window=window, block_for=block
        )
        if locked:
            raise AccountJustLockedError(user, int(block.total_seconds()))
        raise InvalidCredentialsError("E-mail ou senha incorretos")

    if user.email_verified_at is None:
        raise EmailNotVerifiedError("E-mail ainda não confirmado")

    throttle.clear(db, acct_key)
    return user


# ---------- esqueci a senha ----------
def password_reset_mail(db: Session, email: str) -> Mail | None:
    user = db.scalar(select(User).where(User.email == email))
    if user is None or user.status is not AccountStatus.ATIVADA:
        return None
    token = issue_token(db, user, TokenPurpose.RESET_PASSWORD, settings.reset_token_minutes)
    return tpl.reset_password(user.email, user.name, _link("reset-password", token), settings.reset_token_minutes)


def reset_password(db: Session, token: str, new_password: str) -> Mail:
    user_id, _ = consume_token(db, token, TokenPurpose.RESET_PASSWORD)
    user = db.get(User, user_id)
    if user is None:
        raise InvalidLinkError("Link inválido ou expirado")
    try:
        check_strength(new_password, email=user.email, name=user.name)
    except ValueError as exc:
        raise WeakPasswordError(str(exc)) from exc
    now = datetime.now(UTC)
    user.password_hash = hash_password(new_password)
    user.password_changed_at = now  # derruba as sessões abertas
    if user.email_verified_at is None:
        user.email_verified_at = now  # abrir o link prova que o e-mail é dela
    throttle.clear(db, throttle.key_for("login:acct", user.email))  # destrava o login
    db.flush()
    return tpl.password_changed(user.email, user.name)
