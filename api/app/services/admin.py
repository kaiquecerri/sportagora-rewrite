"""Regras do painel de administração (todas exigem administrador na rota)."""
from datetime import UTC, datetime

from sqlalchemy import func, select
from sqlalchemy.exc import IntegrityError
from sqlalchemy.orm import Session, joinedload

from app.core.exceptions import (
    AdminSelfActionError,
    EmailAlreadyRegisteredError,
    EventNotFoundError,
    SportInUseError,
    SportNameTakenError,
    SportNotFoundError,
    UserNotFoundError,
    WeakPasswordError,
)
from app.core.passwords import check_strength
from app.core.security import hash_password
from app.models import (
    AccountStatus,
    AuthToken,
    Event,
    PermissionType,
    Registration,
    Sport,
    Ticket,
    User,
)
from app.schemas.admin import (
    AdminEventFilters,
    AdminEventRead,
    AdminStats,
    AdminUserCreate,
    AdminUserFilters,
    AdminUserRead,
    AdminUserUpdate,
    OwnerRead,
)
from app.services.events import _escape_like

COUNT_CAP = 10_000


# ---------- painel ----------
def stats(db: Session) -> AdminStats:
    now = datetime.now(UTC)
    count = lambda q: db.scalar(q) or 0
    live = User.status != AccountStatus.EXCLUIDA
    return AdminStats(
        users=count(select(func.count()).select_from(User).where(live)),
        organizers=count(select(func.count()).select_from(User).where(live, User.permission == PermissionType.ORGANIZADOR)),
        admins=count(select(func.count()).select_from(User).where(live, User.permission == PermissionType.ADMINISTRADOR)),
        events_active=count(select(func.count()).select_from(Event).where(Event.active.is_(True))),
        events_upcoming=count(select(func.count()).select_from(Event).where(Event.active.is_(True), Event.ends_at > now)),
        registrations=count(select(func.count()).select_from(Registration)),
        sports=count(select(func.count()).select_from(Sport)),
    )


# ---------- usuários ----------
def _user_row(user: User, events: int, registrations: int) -> AdminUserRead:
    out = AdminUserRead.model_validate(user)
    out.events_count, out.registrations_count = events, registrations
    return out


def _counts(db: Session, user_ids: list[int]) -> tuple[dict[int, int], dict[int, int]]:
    ev = dict(db.execute(select(Event.user_id, func.count()).where(Event.user_id.in_(user_ids)).group_by(Event.user_id)).all())
    rg = dict(db.execute(select(Registration.user_id, func.count()).where(Registration.user_id.in_(user_ids)).group_by(Registration.user_id)).all())
    return ev, rg


def list_users(db: Session, f: AdminUserFilters) -> tuple[list[AdminUserRead], int]:
    conditions = []
    # excluídas só aparecem se o filtro pedir
    conditions.append(User.status == f.status if f.status else User.status != AccountStatus.EXCLUIDA)
    if f.permission:
        conditions.append(User.permission == f.permission)
    if f.q:
        like = f"%{_escape_like(f.q)}%"
        conditions.append(User.name.ilike(like, escape="\\") | User.email.ilike(like, escape="\\"))
    total = db.scalar(select(func.count()).select_from(select(User.id).where(*conditions).limit(COUNT_CAP).subquery()))
    users = db.scalars(select(User).where(*conditions).order_by(User.id.desc()).limit(f.limit).offset(f.offset)).all()
    ev, rg = _counts(db, [u.id for u in users])
    return [_user_row(u, ev.get(u.id, 0), rg.get(u.id, 0)) for u in users], total


def get_user(db: Session, user_id: int) -> User:
    user = db.get(User, user_id)
    if user is None or user.status is AccountStatus.EXCLUIDA:
        raise UserNotFoundError("Usuário não encontrado")
    return user


def user_detail(db: Session, user: User) -> AdminUserRead:
    ev, rg = _counts(db, [user.id])
    return _user_row(user, ev.get(user.id, 0), rg.get(user.id, 0))


def create_user(db: Session, data: AdminUserCreate) -> User:
    user = User(
        name=data.name,
        email=data.email,
        password_hash=hash_password(data.password),
        birth_date=data.birth_date,
        permission=data.permission,
        status=AccountStatus.ATIVADA,
        email_verified_at=datetime.now(UTC),
    )
    try:
        with db.begin_nested():
            db.add(user)
            db.flush()
    except IntegrityError as exc:
        if "uq_users_email" in str(exc.orig):
            raise EmailAlreadyRegisteredError("E-mail já cadastrado") from exc
        raise
    return user


def update_user(db: Session, admin: User, user_id: int, data: AdminUserUpdate) -> User:
    user = get_user(db, user_id)
    changes = data.model_dump(exclude_unset=True, exclude_none=True)
    password = changes.pop("password", None)
    if user.id == admin.id and (
        ("permission" in changes and changes["permission"] != user.permission)
        or ("status" in changes and changes["status"] != user.status)
    ):
        raise AdminSelfActionError("Você não pode mudar o próprio perfil de acesso ou status")
    if password:
        try:
            check_strength(password, email=changes.get("email", user.email), name=changes.get("name", user.name))
        except ValueError as exc:
            raise WeakPasswordError(str(exc)) from exc
        user.password_hash = hash_password(password)
        user.password_changed_at = datetime.now(UTC)  # encerra as sessões da pessoa
    try:
        with db.begin_nested():
            for field, value in changes.items():
                setattr(user, field, value)
            if "email" in changes and changes["email"] != user.email:
                user.email_verified_at = datetime.now(UTC)  # o admin confirmou o endereço
            db.flush()
    except IntegrityError as exc:
        if "uq_users_email" in str(exc.orig):
            raise EmailAlreadyRegisteredError("E-mail já cadastrado") from exc
        raise
    return user


def delete_user(db: Session, admin: User, user_id: int) -> list[str | None]:
    """Exclusão lógica: a pessoa some do site e perde o acesso, mas eventos e ingressos já
    vendidos continuam existindo (histórico). Os dados pessoais são apagados e o e-mail liberado.
    Devolve os arquivos de imagem a apagar depois do commit."""
    user = get_user(db, user_id)
    if user.id == admin.id:
        raise AdminSelfActionError("Você não pode excluir a própria conta")
    old = [user.icon, user.banner]
    user.status = AccountStatus.EXCLUIDA
    user.deleted_at = datetime.now(UTC)
    user.name = "Usuário removido"
    user.email = f"removido+{user.id}@removido.invalid"
    user.icon = user.banner = None
    user.birth_date = None
    user.password_hash = hash_password(f"x-{user.id}-{datetime.now(UTC).timestamp()}")  # inutiliza a senha
    db.query(AuthToken).filter(AuthToken.user_id == user.id).delete()
    # os eventos dela saem do ar
    db.query(Event).filter(Event.user_id == user.id).update({"active": False})
    db.flush()
    return old


# ---------- eventos ----------
def list_events(db: Session, f: AdminEventFilters) -> tuple[list[AdminEventRead], int]:
    conditions = []
    if f.state == "active":
        conditions.append(Event.active.is_(True))
    elif f.state == "inactive":
        conditions.append(Event.active.is_(False))
    if f.sport_id is not None:
        conditions.append(Event.sport_id == f.sport_id)
    if f.q:
        conditions.append(Event.title.ilike(f"%{_escape_like(f.q)}%", escape="\\"))
    total = db.scalar(select(func.count()).select_from(select(Event.id).where(*conditions).limit(COUNT_CAP).subquery()))
    events = db.scalars(
        select(Event)
        .options(joinedload(Event.sport), joinedload(Event.address))
        .where(*conditions)
        .order_by(Event.id.desc())
        .limit(f.limit)
        .offset(f.offset)
    ).all()
    ids = [e.id for e in events]
    owners = {u.id: u for u in db.scalars(select(User).where(User.id.in_({e.user_id for e in events})))}
    sold = dict(
        db.execute(select(Ticket.event_id, func.coalesce(func.sum(Ticket.sold), 0)).where(Ticket.event_id.in_(ids)).group_by(Ticket.event_id)).all()
    )
    items = [
        AdminEventRead(
            id=e.id, title=e.title, starts_at=e.starts_at, ends_at=e.ends_at, active=e.active, banner=e.banner,
            sport=e.sport, address=e.address,
            owner=OwnerRead(id=e.user_id, name=owners[e.user_id].name, email=owners[e.user_id].email),
            tickets_sold=int(sold.get(e.id, 0)),
        )
        for e in events
    ]
    return items, total


def restore_event(db: Session, event_id: int) -> None:
    event = db.get(Event, event_id)
    if event is None:
        raise EventNotFoundError("Evento não encontrado")
    event.active = True
    db.flush()


# ---------- esportes ----------
def create_sport(db: Session, name: str) -> Sport:
    sport = Sport(name=name)
    try:
        with db.begin_nested():
            db.add(sport)
            db.flush()
    except IntegrityError as exc:
        raise SportNameTakenError("Já existe um esporte com esse nome") from exc
    return sport


def rename_sport(db: Session, sport_id: int, name: str) -> Sport:
    sport = db.get(Sport, sport_id)
    if sport is None:
        raise SportNotFoundError("Esporte não encontrado")
    try:
        with db.begin_nested():
            sport.name = name
            db.flush()
    except IntegrityError as exc:
        raise SportNameTakenError("Já existe um esporte com esse nome") from exc
    return sport


def delete_sport(db: Session, sport_id: int) -> list[str | None]:
    sport = db.get(Sport, sport_id)
    if sport is None:
        raise SportNotFoundError("Esporte não encontrado")
    if db.scalar(select(func.count()).select_from(Event).where(Event.sport_id == sport_id)):
        raise SportInUseError("Esse esporte tem eventos e não pode ser excluído")
    old = [sport.icon, sport.banner]
    db.delete(sport)
    db.flush()
    return old
