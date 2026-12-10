"""Painel do organizador: totais por evento, receita, presença e fila."""
from datetime import UTC, datetime
from decimal import Decimal

from app.core.security import create_access_token
from app.models import AccountStatus, PermissionType, WaitlistEntry
from tests.factories import make_event, make_registration, make_ticket, make_user


def _h(user):
    return {"Authorization": f"Bearer {create_access_token(user.id)}"}


def test_dashboard_numbers(client, db):
    owner = make_user(db, status=AccountStatus.ATIVADA, permission=PermissionType.ORGANIZADOR)
    event = make_event(db, owner=owner, title="Meu evento")
    paid_t = make_ticket(db, event, value=30, quantity=10)
    free_t = make_ticket(db, event, name="Grátis", value=0, quantity=5)
    now = datetime.now(UTC)
    make_registration(db, ticket=paid_t, paid_at=now, price_paid=Decimal("30.00"), used_at=now)
    make_registration(db, ticket=paid_t, paid_at=now, price_paid=Decimal("30.00"))
    make_registration(db, ticket=paid_t)  # reserva pendente
    make_registration(db, ticket=free_t, paid_at=now, price_paid=Decimal(0))
    db.add(WaitlistEntry(ticket_id=free_t.id, user_id=make_user(db).id))
    make_event(db, owner=owner, title="Sem movimento")
    make_registration(db, ticket=make_ticket(db, make_event(db)), paid_at=now, price_paid=Decimal(99))  # de outro

    r = client.get("/users/me/dashboard", headers=_h(owner))
    assert r.status_code == 200
    d = r.json()
    assert (d["events"], d["confirmed"], d["checked_in"], d["waitlist"]) == (2, 3, 1, 1)
    assert Decimal(d["revenue"]) == Decimal("60.00")
    row = next(e for e in d["per_event"] if e["title"] == "Meu evento")
    assert (row["capacity"], row["confirmed"], row["pending"], row["checked_in"], row["waitlist"]) == (15, 3, 1, 1, 1)
    assert len(d["last_days"]) == 14 and d["last_days"][-1]["count"] == 3
    assert sum(x["count"] for x in d["last_days"]) == 3


def test_dashboard_needs_organizer(client, db):
    common = make_user(db, status=AccountStatus.ATIVADA)
    assert client.get("/users/me/dashboard", headers=_h(common)).status_code == 403
    assert client.get("/users/me/dashboard").status_code == 401
