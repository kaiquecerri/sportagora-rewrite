"""Dados fixos para os testes ponta a ponta (Playwright). Idempotente.

    python -m scripts.seed_e2e

Cria 3 contas verificadas (senha `E2e-Senha-123!`), um evento com vagas e um evento lotado.
"""
from datetime import UTC, datetime, timedelta

from sqlalchemy import delete, select

from app.core.security import hash_password
from app.db.session import SessionLocal
from app.models import (
    AccountStatus,
    Address,
    Event,
    PermissionType,
    Registration,
    Sport,
    Ticket,
    User,
    WaitlistEntry,
)

PASSWORD = "E2e-Senha-123!"


def _user(db, email: str, name: str, permission=PermissionType.COMUM) -> User:
    user = db.scalar(select(User).where(User.email == email))
    if user is None:
        user = User(
            name=name, email=email, password_hash=hash_password(PASSWORD), permission=permission,
            status=AccountStatus.ATIVADA, email_verified_at=datetime.now(UTC),
        )
        db.add(user)
        db.flush()
    return user


def _event(db, owner: User, title: str, quantity: int, sold: int) -> None:
    if db.scalar(select(Event).where(Event.title == title)):
        return
    start = datetime.now(UTC) + timedelta(days=15)
    event = Event(
        user_id=owner.id, sport_id=db.scalar(select(Sport.id).where(Sport.name == "Futebol")),
        address=Address(uf="SP", city="Barueri", street="Rua dos Testes"), title=title,
        description="Evento criado pelo seed dos testes ponta a ponta.", starts_at=start, ends_at=start + timedelta(hours=2),
    )
    db.add(event)
    db.flush()
    db.add(Ticket(event_id=event.id, name="Livre", value=0, quantity=quantity, sold=sold))


def _reset(db) -> None:
    """Zera inscrições, filas e favoritos dos eventos [E2E]: cada execução parte do mesmo estado."""
    tickets = select(Ticket.id).join(Event, Event.id == Ticket.event_id).where(Event.title.like("[E2E]%"))
    db.execute(delete(WaitlistEntry).where(WaitlistEntry.ticket_id.in_(tickets)))
    db.execute(delete(Registration).where(Registration.ticket_id.in_(tickets)))
    for ticket in db.scalars(select(Ticket).join(Event, Event.id == Ticket.event_id).where(Event.title.like("[E2E]%"))):
        ticket.sold = 1 if ticket.quantity == 1 else 0  # o evento lotado tem 1 vaga já ocupada


with SessionLocal() as db:
    org = _user(db, "e2e.org@teste.local", "Organizador E2E", PermissionType.ORGANIZADOR)
    _user(db, "e2e.a@teste.local", "Ana E2E")
    _user(db, "e2e.b@teste.local", "Bruno E2E")
    _event(db, org, "[E2E] Pelada com vagas", quantity=5, sold=0)
    _event(db, org, "[E2E] Pelada lotada", quantity=1, sold=1)
    db.flush()
    _reset(db)
    db.commit()
    print("seed e2e ok")
