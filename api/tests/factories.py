"""Funções auxiliares para criar registros válidos nos testes."""
import uuid
from datetime import UTC, datetime, timedelta

from sqlalchemy import select
from sqlalchemy.orm import Session

from app.models import Address, Event, Registration, Sport, Ticket, User


def make_user(db: Session, **overrides) -> User:
    data = {
        "name": "Usuário Teste",
        "email": f"{uuid.uuid4().hex}@teste.com",
        "password_hash": "hash-qualquer",
        "email_verified_at": datetime.now(UTC),
    }
    data.update(overrides)
    user = User(**data)
    db.add(user)
    db.flush()
    return user


def get_sport(db: Session, name: str = "Futebol") -> Sport:
    """Esporte vindo do seed da migration."""
    return db.scalars(select(Sport).where(Sport.name == name)).one()


def make_address(db: Session, **overrides) -> Address:
    data = {"uf": "SP", "city": "Barueri"}
    data.update(overrides)
    address = Address(**data)
    db.add(address)
    db.flush()
    return address


def make_event(db: Session, owner: User | None = None, **overrides) -> Event:
    owner = owner or make_user(db)
    start = datetime.now(UTC) + timedelta(days=7)
    data = {
        "user_id": owner.id,
        "sport_id": get_sport(db).id,
        "address_id": make_address(db).id,
        "title": "Pelada de sábado",
        "description": "Evento de teste",
        "starts_at": start,
        "ends_at": start + timedelta(hours=2),
    }
    data.update(overrides)
    event = Event(**data)
    db.add(event)
    db.flush()
    return event


def make_ticket(db: Session, event: Event | None = None, **overrides) -> Ticket:
    event = event or make_event(db)
    data = {"event_id": event.id, "name": "Inteira", "value": 20, "quantity": 10}
    data.update(overrides)
    ticket = Ticket(**data)
    db.add(ticket)
    db.flush()
    return ticket


def make_registration(
    db: Session, user: User | None = None, ticket: Ticket | None = None, **overrides
) -> Registration:
    user = user or make_user(db)
    ticket = ticket or make_ticket(db)
    data = {"user_id": user.id, "ticket_id": ticket.id}
    data.update(overrides)
    registration = Registration(**data)
    db.add(registration)
    db.flush()
    return registration
