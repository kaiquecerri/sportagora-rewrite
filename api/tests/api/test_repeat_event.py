"""Repetir evento: cópias futuras com os mesmos ingressos, respeitando o plano."""
from datetime import UTC, datetime, timedelta

from app.core.security import create_access_token
from app.models import AccountStatus, Event, PermissionType, Registration, Ticket
from tests.factories import make_event, make_registration, make_ticket, make_user


def _h(user):
    return {"Authorization": f"Bearer {create_access_token(user.id)}"}


def _owner(db, **kw):
    return make_user(db, status=AccountStatus.ATIVADA, permission=PermissionType.ADMINISTRADOR, **kw)


def test_weekly_copies_keep_tickets_and_start_clean(client, db):
    owner = _owner(db)
    event = make_event(db, owner=owner, title="Pelada")
    ticket = make_ticket(db, event, name="Inteira", value=15, quantity=8)
    make_registration(db, ticket=ticket, paid_at=datetime.now(UTC))
    ticket.sold = 1
    db.flush()

    r = client.post(f"/events/{event.id}/repeat", json={"frequency": "semanal", "count": 3}, headers=_h(owner))
    assert r.status_code == 201
    items = r.json()
    assert [i["title"] for i in items] == ["Pelada"] * 3
    starts = [datetime.fromisoformat(i["starts_at"]) for i in items]
    assert [(b - a) for a, b in zip([event.starts_at, *starts], starts, strict=False)] == [timedelta(weeks=1)] * 3
    copy_tickets = client.get(f"/events/{items[0]['id']}/tickets").json()
    assert len(copy_tickets) == 1 and copy_tickets[0]["quantity"] == 8 and copy_tickets[0]["sold"] == 0
    assert db.query(Registration).count() == 1  # nenhuma inscrição copiada
    assert items[0]["id"] != event.id and db.query(Event).count() == 4
    assert db.query(Ticket).count() == 4


def test_monthly_clamps_day_and_skips_past_dates(client, db):
    owner = _owner(db)
    start = datetime(2026, 1, 31, 20, tzinfo=UTC)  # base no passado
    event = make_event(db, owner=owner, starts_at=start, ends_at=start + timedelta(hours=2))
    r = client.post(f"/events/{event.id}/repeat", json={"frequency": "mensal", "count": 2}, headers=_h(owner))
    assert r.status_code == 201
    got = [datetime.fromisoformat(i["starts_at"]) for i in r.json()]
    assert all(g > datetime.now(UTC) for g in got) and got[1].month != got[0].month


def test_repeat_rules(client, db):
    owner = make_user(db, status=AccountStatus.ATIVADA, permission=PermissionType.ORGANIZADOR)
    other = make_user(db, status=AccountStatus.ATIVADA, permission=PermissionType.ORGANIZADOR)
    event = make_event(db, owner=owner)
    body = {"frequency": "semanal", "count": 1}
    assert client.post(f"/events/{event.id}/repeat", json=body, headers=_h(other)).status_code == 403
    assert client.post("/events/999999/repeat", json=body, headers=_h(owner)).status_code == 404
    assert client.post(f"/events/{event.id}/repeat", json={"frequency": "diaria", "count": 1}, headers=_h(owner)).status_code == 422
    assert client.post(f"/events/{event.id}/repeat", json={"frequency": "semanal", "count": 13}, headers=_h(owner)).status_code == 422
    assert client.post(f"/events/{event.id}/repeat", json=body).status_code == 401


def test_repeat_respects_plan_limit_and_creates_nothing(client, db):
    owner = make_user(db, status=AccountStatus.ATIVADA, permission=PermissionType.ORGANIZADOR)
    event = make_event(db, owner=owner)
    before = db.query(Event).count()
    r = client.post(f"/events/{event.id}/repeat", json={"frequency": "semanal", "count": 12}, headers=_h(owner))
    assert r.status_code == 409 and "plano" in r.json()["detail"].lower()
    db.expire_all()
    assert db.query(Event).count() == before
