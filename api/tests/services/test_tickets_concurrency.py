"""Concorrência real: várias conexões disputando os últimos ingressos.

Estes testes COMMITAM dados (precisam de várias conexões enxergando o mesmo
banco), então não usam a fixture `db` com rollback e limpam tudo no final.
"""
import threading
import uuid
from datetime import UTC, datetime, timedelta

import pytest
from sqlalchemy import delete, func, select, text
from sqlalchemy.orm import Session

from app.core.exceptions import SoldOutError
from app.db.session import engine
from app.models import AccountStatus, Address, Event, Registration, Sport, Ticket, User
from app.services import tickets as tickets_service

THREADS = 12


@pytest.fixture
def committed_ticket():
    """Cria evento + ingresso de verdade no banco e remove tudo depois."""
    created = {}

    def _make(quantity: int, users: int = THREADS):
        with Session(engine) as s:
            owner = User(name="Dono", email=f"{uuid.uuid4().hex}@c.com", password_hash="x",
                         status=AccountStatus.ATIVADA)
            buyers = [
                User(name="Comprador", email=f"{uuid.uuid4().hex}@c.com", password_hash="x",
                     status=AccountStatus.ATIVADA)
                for _ in range(users)
            ]
            address = Address(uf="SP", city="Barueri")
            s.add_all([owner, address, *buyers])
            s.flush()
            sport_id = s.scalar(select(Sport.id).limit(1))
            start = datetime.now(UTC) + timedelta(days=3)
            event = Event(user_id=owner.id, sport_id=sport_id, address_id=address.id, title="Concorrência",
                          description="x", starts_at=start, ends_at=start + timedelta(hours=1))
            s.add(event)
            s.flush()
            ticket = Ticket(event_id=event.id, name="Único", value=0, quantity=quantity, sold=0)
            s.add(ticket)
            s.commit()
            created.update(
                ticket_id=ticket.id, event_id=event.id, address_id=address.id,
                user_ids=[owner.id, *[b.id for b in buyers]], buyer_ids=[b.id for b in buyers],
            )
        return created

    yield _make

    if created:
        with Session(engine) as s:
            s.execute(delete(Registration).where(Registration.ticket_id == created["ticket_id"]))
            s.execute(delete(Ticket).where(Ticket.id == created["ticket_id"]))
            s.execute(delete(Event).where(Event.id == created["event_id"]))
            s.execute(delete(Address).where(Address.id == created["address_id"]))
            s.execute(delete(User).where(User.id.in_(created["user_ids"])))
            s.commit()


def _race(ticket_id: int, buyer_ids: list[int]):
    """Dispara um registro por thread, todas liberadas ao mesmo tempo."""
    barrier = threading.Barrier(len(buyer_ids))
    results: list[str] = []
    lock = threading.Lock()

    def worker(user_id: int):
        with Session(engine) as s:
            user = s.get(User, user_id)
            barrier.wait()
            try:
                tickets_service.register(s, user, ticket_id)
                s.commit()
                outcome = "ok"
            except SoldOutError:
                s.rollback()
                outcome = "esgotado"
            except Exception as exc:  # noqa: BLE001  qualquer outra falha é bug
                s.rollback()
                outcome = f"erro:{type(exc).__name__}:{exc}"
        with lock:
            results.append(outcome)

    threads = [threading.Thread(target=worker, args=(uid,)) for uid in buyer_ids]
    for t in threads:
        t.start()
    for t in threads:
        t.join(timeout=30)
    return results


def test_last_tickets_are_never_oversold(committed_ticket):
    data = committed_ticket(quantity=3)
    results = _race(data["ticket_id"], data["buyer_ids"])

    assert sorted(results) == ["esgotado"] * (THREADS - 3) + ["ok"] * 3, results
    with Session(engine) as s:
        assert s.scalar(select(Ticket.sold).where(Ticket.id == data["ticket_id"])) == 3
        regs = s.scalar(
            select(func.count()).select_from(Registration).where(Registration.ticket_id == data["ticket_id"])
        )
        assert regs == 3


def test_single_last_ticket_has_exactly_one_winner(committed_ticket):
    data = committed_ticket(quantity=1)
    results = _race(data["ticket_id"], data["buyer_ids"])
    assert results.count("ok") == 1
    assert results.count("esgotado") == THREADS - 1


def test_database_check_is_the_last_barrier(committed_ticket):
    """Mesmo se alguém burlar a regra do service, o CHECK sold <= quantity segura."""
    data = committed_ticket(quantity=1, users=1)
    with Session(engine) as s, pytest.raises(Exception, match="sold_lte_quantity"):
        s.execute(text("UPDATE tickets SET sold = 2 WHERE id = :id"), {"id": data["ticket_id"]})
