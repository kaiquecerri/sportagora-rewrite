from datetime import UTC, datetime

from sqlalchemy import func, select, update
from sqlalchemy.exc import IntegrityError
from sqlalchemy.orm import Session

from app.core.config import settings
from app.core.exceptions import (
    EmailAlreadyRegisteredError,
    InvalidCredentialsError,
    InvalidLinkError,
    LastAdminError,
    WeakPasswordError,
)
from app.core.passwords import check_strength
from app.core.security import hash_password, verify_password
from app.models import (
    AccountStatus,
    AuthToken,
    Event,
    PermissionType,
    Registration,
    Ticket,
    TokenPurpose,
    User,
)
from app.schemas import UserUpdate
from app.services import auth as auth_service
from app.services import email_templates as tpl
from app.services import throttle
from app.services.mailer import Mail


def update_profile(db: Session, user: User, data: UserUpdate) -> User:
    """Altera nome e data de nascimento (null no corpo = não alterar). O e-mail tem fluxo próprio."""
    changes = {k: v for k, v in data.model_dump(exclude_unset=True).items() if v is not None}
    for field, value in changes.items():
        setattr(user, field, value)
    db.flush()
    return user


def erase_user(db: Session, user: User) -> list[str | None]:
    """Exclusão lógica (LGPD): apaga os dados pessoais, libera o e-mail e encerra o acesso.

    Eventos dela saem do ar; ingressos grátis de eventos futuros voltam ao estoque;
    inscrições pagas ou já usadas ficam como histórico anônimo. Devolve as imagens a apagar
    do disco depois do commit."""
    now = datetime.now(UTC)
    old = [user.icon, user.banner]
    user.status = AccountStatus.EXCLUIDA
    user.deleted_at = now
    user.name = "Usuário removido"
    user.email = f"removido+{user.id}@removido.invalid"
    user.icon = user.banner = None
    user.birth_date = None
    user.pix_key = None
    user.password_hash = hash_password(f"x-{user.id}-{now.timestamp()}")  # inutiliza a senha
    db.query(AuthToken).filter(AuthToken.user_id == user.id).delete()
    db.query(Event).filter(Event.user_id == user.id).update({"active": False})
    rows = db.execute(
        select(Registration, Ticket)
        .join(Ticket, Registration.ticket_id == Ticket.id)
        .join(Event, Ticket.event_id == Event.id)
        .where(
            Registration.user_id == user.id,
            Registration.used_at.is_(None),
            Registration.price_paid == 0,
            Event.starts_at > now,
        )
        .with_for_update(of=Ticket)
    ).all()
    for registration, ticket in rows:
        ticket.sold -= 1
        db.delete(registration)
    db.flush()
    from app.services import waitlist

    for ticket in {t.id: t for _, t in rows}.values():
        waitlist.promote(db, ticket)
    return old


def delete_own_account(db: Session, user: User, password: str) -> list[str | None]:
    _require_password(db, user, password, "pwcheck")
    if user.permission == PermissionType.ADMINISTRADOR:
        others = db.scalar(
            select(func.count(User.id)).where(
                User.permission == PermissionType.ADMINISTRADOR,
                User.status == AccountStatus.ATIVADA,
                User.id != user.id,
            )
        )
        if not others:
            raise LastAdminError("Você é o único administrador: promova outra pessoa antes de excluir a conta")
    return erase_user(db, user)


def export_data(db: Session, user: User) -> dict:
    """Cópia dos dados da pessoa (LGPD: acesso e portabilidade)."""
    events = db.scalars(select(Event).where(Event.user_id == user.id).order_by(Event.id)).all()
    regs = db.execute(
        select(Registration, Ticket, Event)
        .join(Ticket, Registration.ticket_id == Ticket.id)
        .join(Event, Ticket.event_id == Event.id)
        .where(Registration.user_id == user.id)
        .order_by(Registration.id)
    ).all()
    iso = lambda v: v.isoformat() if v else None
    return {
        "exported_at": datetime.now(UTC).isoformat(),
        "profile": {
            "id": user.id,
            "name": user.name,
            "email": user.email,
            "birth_date": iso(user.birth_date),
            "permission": user.permission.value,
            "created_at": iso(user.created_at),
            "email_verified_at": iso(user.email_verified_at),
            "terms_accepted_at": iso(user.terms_accepted_at),
            "terms_version": user.terms_version,
            "pix_key": user.pix_key,
        },
        "events_created": [
            {"id": e.id, "title": e.title, "starts_at": iso(e.starts_at), "active": e.active} for e in events
        ],
        "registrations": [
            {
                "id": r.id,
                "event": e.title,
                "ticket": t.name,
                "created_at": iso(r.created_at),
                "paid_at": iso(r.paid_at),
                "used_at": iso(r.used_at),
                "price_paid": str(r.price_paid) if r.price_paid is not None else None,
            }
            for r, t, e in regs
        ],
    }


def _require_password(db: Session, user: User, password: str, key_name: str) -> None:
    """Confere a senha atual com limite de erros (quem roubou uma sessão não pode adivinhar a senha)."""
    key = throttle.key_for(key_name, str(user.id))
    throttle.ensure_not_blocked(db, key)
    if not verify_password(password, user.password_hash):
        throttle.register_failure(
            db, key, max_attempts=settings.login_max_attempts, window=_minutes(), block_for=_minutes()
        )
        raise InvalidCredentialsError("Senha atual incorreta")
    throttle.clear(db, key)


def _minutes():
    from datetime import timedelta

    return timedelta(minutes=settings.login_block_minutes)


def change_password(db: Session, user: User, current_password: str, new_password: str) -> Mail:
    _require_password(db, user, current_password, "pwcheck")
    try:
        check_strength(new_password, email=user.email, name=user.name)
    except ValueError as exc:
        raise WeakPasswordError(str(exc)) from exc
    user.password_hash = hash_password(new_password)
    user.password_changed_at = datetime.now(UTC)  # encerra as outras sessões
    db.flush()
    return tpl.password_changed(user.email, user.name)


def start_email_change(db: Session, user: User, new_email: str, current_password: str) -> list[Mail]:
    """Pede a troca de e-mail: exige a senha e manda link ao ENDEREÇO NOVO (a troca só vale ao confirmar).

    Se o endereço já estiver em uso, nada é enviado e a resposta é a mesma (não revela quem tem conta).
    """
    _require_password(db, user, current_password, "pwcheck")
    if new_email == user.email:
        return []
    if db.scalar(select(User.id).where(User.email == new_email)) is not None:
        return []
    token = auth_service.issue_token(
        db, user, TokenPurpose.CHANGE_EMAIL, settings.email_change_token_minutes, new_email=new_email
    )
    link = auth_service._link("confirm-email", token)
    return [
        tpl.confirm_new_email(new_email, user.name, link, settings.email_change_token_minutes),
        tpl.email_change_requested(user.email, user.name, new_email),  # aviso ao endereço antigo
    ]


def confirm_email_change(db: Session, token: str) -> Mail:
    user_id, new_email = auth_service.consume_token(db, token, TokenPurpose.CHANGE_EMAIL)
    user = db.get(User, user_id)
    if user is None or not new_email:
        raise InvalidLinkError("Link inválido ou expirado")
    old_email = user.email
    try:
        with db.begin_nested():  # o e-mail único é garantido pelo banco, sem corrida
            user.email = new_email
            user.email_verified_at = datetime.now(UTC)
            db.flush()
    except IntegrityError as exc:
        if "uq_users_email" in str(exc.orig):
            raise EmailAlreadyRegisteredError("E-mail já cadastrado") from exc
        raise
    # invalida links de reset que ainda estivessem pendentes para o endereço antigo
    db.execute(
        update(auth_service.AuthToken)
        .where(auth_service.AuthToken.user_id == user.id, auth_service.AuthToken.used_at.is_(None))
        .values(used_at=datetime.now(UTC))
    )
    return tpl.email_changed(old_email, user.name, new_email)
