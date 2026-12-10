import calendar
from datetime import UTC, datetime, timedelta

from sqlalchemy import func, select
from sqlalchemy.orm import Session, contains_eager, joinedload

from app.core.exceptions import (
    EventAlreadyStartedError,
    EventNotFoundError,
    InvalidEventDatesError,
    NotEventOwnerError,
    SportNotFoundError,
)
from app.models import Address, Event, PermissionType, Sport, Ticket, User
from app.schemas import EventCreate, EventFilters, EventUpdate, RepeatIn
from app.schemas.event import MAX_EVENT_DURATION


def attach_ticket_summary(db: Session, events: list[Event]) -> list[Event]:
    """Preenche `min_price` e `spots_left` (para os cards da listagem) com uma consulta só."""
    ids = [e.id for e in events]
    summary = {}
    if ids:
        rows = db.execute(
            select(Ticket.event_id, func.min(Ticket.value), func.sum(Ticket.quantity - Ticket.sold))
            .where(Ticket.event_id.in_(ids))
            .group_by(Ticket.event_id)
        ).all()
        summary = {r[0]: (r[1], int(r[2] or 0)) for r in rows}
    for e in events:
        price, spots = summary.get(e.id, (None, None))
        e.min_price = price
        e.spots_left = spots
    return events


def _escape_like(text: str) -> str:
    return text.replace("\\", "\\\\").replace("%", "\\%").replace("_", "\\_")


def _get_sport(db: Session, sport_id: int) -> Sport:
    sport = db.get(Sport, sport_id)
    if sport is None:
        raise SportNotFoundError("Esporte não encontrado")
    return sport


def check_can_manage(user: User, event: Event) -> None:
    if event.user_id != user.id and user.permission is not PermissionType.ADMINISTRADOR:
        raise NotEventOwnerError("Você não pode alterar este evento")


def list_sports(db: Session) -> list[Sport]:
    return list(db.scalars(select(Sport).order_by(Sport.name)))


def _shift(moment: datetime, frequency: str, n: int) -> datetime:
    if frequency == "semanal":
        return moment + timedelta(weeks=n)
    if frequency == "quinzenal":
        return moment + timedelta(weeks=2 * n)
    month = moment.month - 1 + n  # mensal: mesmo dia do mês (ou o último, se o mês for menor)
    year, month = moment.year + month // 12, month % 12 + 1
    day = min(moment.day, calendar.monthrange(year, month)[1])
    return moment.replace(year=year, month=month, day=day)


def _duplicate(db: Session, source: Event, starts_at: datetime) -> Event:
    """Cria 1 cópia do evento (e seus ingressos, sem vendas) começando em `starts_at`.
    O banner não é copiado: dois eventos apontando pro mesmo arquivo quebrariam se um deles
    trocasse de banner depois (o upload novo apaga o antigo)."""
    duration = source.ends_at - source.starts_at
    tickets = list(db.scalars(select(Ticket).where(Ticket.event_id == source.id).order_by(Ticket.id)))
    address = Address(**{c: getattr(source.address, c) for c in (
        "cep", "street", "district", "house_number", "complement", "uf", "city", "latitude", "longitude")})
    copy = Event(
        user_id=source.user_id, sport=source.sport, address=address, title=source.title,
        description=source.description, starts_at=starts_at, ends_at=starts_at + duration,
    )
    db.add(copy)
    db.flush()
    for t in tickets:
        db.add(Ticket(event_id=copy.id, name=t.name, value=t.value, quantity=t.quantity))
    db.flush()
    return copy


def repeat_event(db: Session, user: User, event_id: int, data: RepeatIn) -> list[Event]:
    """Copia o evento (e seus ingressos, sem vendas) para as próximas datas da série.

    As datas partem da data original e só entram as que ainda estão no futuro; cada cópia conta
    no limite de eventos do plano (se estourar, nada é criado)."""
    from app.services import plans

    source = get_event(db, event_id)
    check_can_manage(user, source)
    owner = plans.lock_user(db, db.get(User, source.user_id))
    now, copies, step = datetime.now(UTC), [], 0
    while len(copies) < data.count:
        step += 1
        starts = _shift(source.starts_at, data.frequency, step)
        if starts <= now:
            continue
        plans.ensure_can_create_event(db, owner)
        copies.append(_duplicate(db, source, starts))
    return copies


def clone_event(db: Session, user: User, event_id: int) -> Event:
    """Duplica o evento (dados e ingressos) com 1 clique: útil para repetir um evento passado.
    Nasce com data provisória (daqui a 7 dias, mesma hora) para o organizador ajustar."""
    from app.services import plans

    source = get_event(db, event_id)
    check_can_manage(user, source)
    owner = plans.lock_user(db, db.get(User, source.user_id))
    plans.ensure_can_create_event(db, owner)
    starts = datetime.now(UTC).replace(
        hour=source.starts_at.hour, minute=source.starts_at.minute, second=0, microsecond=0
    ) + timedelta(days=7)
    return _duplicate(db, source, starts)


def create_event(db: Session, owner: User, data: EventCreate) -> Event:
    from app.services import plans

    plans.ensure_can_create_event(db, plans.lock_user(db, owner))
    sport = _get_sport(db, data.sport_id)
    address = Address(**data.address.model_dump())
    event = Event(
        user_id=owner.id,
        sport=sport,
        address=address,
        title=data.title,
        description=data.description,
        starts_at=data.starts_at,
        ends_at=data.ends_at,
    )
    db.add(event)
    db.flush()
    _notify_followers(db, owner, event)
    from app.services import saved_searches

    saved_searches.notify_matches(db, event)
    return event


def _notify_followers(db: Session, owner: User, event: Event) -> None:
    from app.services import follows, notifications

    for follower_id in follows.follower_ids(db, owner.id):
        notifications.notify(
            db, follower_id, f"Novo evento de {owner.name}",
            f"{owner.name} publicou \"{event.title}\". Dá uma olhada!", f"/events/{event.id}",
        )


def get_event(db: Session, event_id: int) -> Event:
    """Evento ativo com esporte e endereço carregados (1 query)."""
    event = db.scalar(
        select(Event)
        .options(joinedload(Event.sport), joinedload(Event.address))
        .where(Event.id == event_id, Event.active.is_(True))
    )
    if event is None:
        raise EventNotFoundError("Evento não encontrado")
    return event


COUNT_CAP = 10_000


def upcoming_floor() -> datetime:
    """Menor `starts_at` que um evento "em andamento ou futuro" ainda pode ter.

    Como a duração é limitada a MAX_EVENT_DURATION (veja schemas/event.py e a restrição no banco),
    todo evento com `ends_at > agora` necessariamente começou depois deste instante. Usar isso
    como condição (além de `ends_at > agora`) deixa a consulta pular direto para esta posição no
    índice (starts_at, id), em vez de varrer o histórico inteiro evento por evento: sem isso, a
    busca fica mais lenta para sempre conforme o catálogo cresce.
    """
    return datetime.now(UTC) - MAX_EVENT_DURATION


def list_events(db: Session, filters: EventFilters) -> tuple[list[Event], int]:
    """Eventos ativos que ainda não terminaram, ordenados por data de início."""
    conditions = [Event.active.is_(True), Event.ends_at > datetime.now(UTC), Event.starts_at >= upcoming_floor()]
    if filters.sport_id is not None:
        conditions.append(Event.sport_id == filters.sport_id)
    if filters.uf is not None:
        conditions.append(Address.uf == filters.uf.strip().upper())
    if filters.city is not None:
        conditions.append(func.lower(Address.city) == filters.city.strip().lower())
    if filters.q is not None:
        conditions.append(Event.title.ilike(f"%{_escape_like(filters.q.strip())}%", escape="\\"))
    if filters.starts_from is not None:
        conditions.append(Event.starts_at >= filters.starts_from)
    if filters.starts_to is not None:
        conditions.append(Event.starts_at <= filters.starts_to)

    # O total é contado até COUNT_CAP: contar 100 mil linhas a cada página custa mais que listar.
    # O endereço só entra na conta quando algum filtro o usa.
    count_query = select(Event.id)
    if filters.uf is not None or filters.city is not None:
        count_query = count_query.join(Event.address)
    total = db.scalar(select(func.count()).select_from(count_query.where(*conditions).limit(COUNT_CAP).subquery()))
    events = db.scalars(
        select(Event)
        .join(Event.address)
        .options(contains_eager(Event.address), joinedload(Event.sport))
        .where(*conditions)
        .order_by(Event.starts_at, Event.id)
        .limit(filters.limit)
        .offset(filters.offset)
    ).all()
    return attach_ticket_summary(db, list(events)), total


def list_user_events(db: Session, user_id: int) -> list[Event]:
    """Todos os eventos ativos de um organizador (inclusive os que já terminaram), do mais novo ao mais antigo."""
    events = list(
        db.scalars(
            select(Event)
            .join(Event.address)
            .options(contains_eager(Event.address), joinedload(Event.sport))
            .where(Event.user_id == user_id, Event.active.is_(True))
            .order_by(Event.starts_at.desc(), Event.id.desc())
            .limit(200)
        ).all()
    )
    return attach_ticket_summary(db, events)


def update_event(db: Session, user: User, event_id: int, data: EventUpdate) -> Event:
    event = get_event(db, event_id)
    check_can_manage(user, event)
    if event.starts_at <= datetime.now(UTC):
        raise EventAlreadyStartedError("O evento já começou e não pode ser editado")

    changes = data.model_dump(exclude_unset=True, exclude={"address"})
    changes = {k: v for k, v in changes.items() if v is not None}
    before = (event.starts_at, event.ends_at)

    starts_at = changes.get("starts_at", event.starts_at)
    ends_at = changes.get("ends_at", event.ends_at)
    if ends_at <= starts_at:
        raise InvalidEventDatesError("O fim do evento deve ser depois do início")
    if ends_at - starts_at > MAX_EVENT_DURATION:
        raise InvalidEventDatesError(f"O evento não pode durar mais que {MAX_EVENT_DURATION.days} dias")

    if "sport_id" in changes:
        event.sport = _get_sport(db, changes.pop("sport_id"))
    for field, value in changes.items():
        setattr(event, field, value)
    address_changed = False
    if data.address is not None:
        new_address = data.address.model_dump()
        address_changed = any(getattr(event.address, f) != v for f, v in new_address.items())
        for field, value in new_address.items():
            setattr(event.address, field, value)

    db.flush()
    if before != (event.starts_at, event.ends_at) or address_changed:
        from app.services import notifications

        notifications.notify_event_registrants(
            db, event, f"Evento alterado: {event.title}",
            "A data, o horário ou o local mudou. Confira os detalhes do evento antes de ir.",
        )
    return event


def deactivate_event(db: Session, user: User, event_id: int) -> None:
    """Soft delete: registrations e tickets dependem do evento."""
    event = get_event(db, event_id)
    check_can_manage(user, event)
    event.active = False
    db.flush()
    from app.services import notifications

    notifications.notify_event_registrants(
        db, event, f"Evento cancelado: {event.title}",
        "O organizador cancelou este evento. Se você pagou, entre em contato com o organizador sobre o estorno.",
    )
