"""Inscrições: POST /tickets/{id}/registrations, GET /users/me/registrations, DELETE /registrations/{id}."""
from datetime import UTC, datetime, timedelta
from decimal import Decimal

from sqlalchemy import select

from app.core.security import create_access_token
from app.models import AccountStatus, Registration, Ticket
from tests.factories import make_event, make_registration, make_ticket, make_user


def _user(db):
    return make_user(db, status=AccountStatus.ATIVADA)


def _h(user):
    return {"Authorization": f"Bearer {create_access_token(user.id)}"}


def _sold(db, ticket):
    db.refresh(ticket)
    return ticket.sold


# ---------- POST /tickets/{id}/registrations ----------
def test_register_free_ticket_is_paid_instantly(client, db):
    user, t = _user(db), make_ticket(db, value=0)
    r = client.post(f"/tickets/{t.id}/registrations", headers=_h(user))
    assert r.status_code == 201
    body = r.json()
    assert body["ticket_id"] == t.id and body["event_id"] == t.event_id
    assert body["status"] == "pago"
    assert Decimal(body["price_paid"]) == 0
    assert _sold(db, t) == 1


def test_register_paid_ticket_is_pending(client, db):
    user, t = _user(db), make_ticket(db, value=20)
    body = client.post(f"/tickets/{t.id}/registrations", headers=_h(user)).json()
    assert body["status"] == "pendente"
    assert body["paid_at"] is None and body["price_paid"] is None
    assert _sold(db, t) == 1


def test_register_requires_login(client, db):
    t = make_ticket(db)
    assert client.post(f"/tickets/{t.id}/registrations").status_code == 401


def test_register_not_found_and_inactive_event(client, db):
    user = _user(db)
    assert client.post("/tickets/99999999/registrations", headers=_h(user)).status_code == 404
    t = make_ticket(db, make_event(db, active=False))
    assert client.post(f"/tickets/{t.id}/registrations", headers=_h(user)).status_code == 404


def test_register_sold_out_409_and_sold_not_changed(client, db):
    t = make_ticket(db, quantity=2, sold=2)
    r = client.post(f"/tickets/{t.id}/registrations", headers=_h(_user(db)))
    assert r.status_code == 409
    assert _sold(db, t) == 2


def test_register_last_ticket_then_sold_out(client, db):
    t = make_ticket(db, quantity=1)
    assert client.post(f"/tickets/{t.id}/registrations", headers=_h(_user(db))).status_code == 201
    assert client.post(f"/tickets/{t.id}/registrations", headers=_h(_user(db))).status_code == 409
    assert _sold(db, t) == 1


def test_register_ended_event_409(client, db):
    now = datetime.now(UTC)
    ev = make_event(db, starts_at=now - timedelta(days=2), ends_at=now - timedelta(days=1))
    t = make_ticket(db, ev)
    assert client.post(f"/tickets/{t.id}/registrations", headers=_h(_user(db))).status_code == 409


def test_register_ongoing_event_still_allowed(client, db):
    now = datetime.now(UTC)
    ev = make_event(db, starts_at=now - timedelta(hours=1), ends_at=now + timedelta(hours=2))
    t = make_ticket(db, ev, value=0)
    assert client.post(f"/tickets/{t.id}/registrations", headers=_h(_user(db))).status_code == 201


# ---------- GET /users/me/registrations ----------
def test_my_registrations_only_mine_sorted(client, db):
    me, other = _user(db), _user(db)
    now = datetime.now(UTC)
    late = make_event(db, title="Tarde", starts_at=now + timedelta(days=9), ends_at=now + timedelta(days=9, hours=1))
    soon = make_event(db, title="Cedo", starts_at=now + timedelta(days=2), ends_at=now + timedelta(days=2, hours=1))
    r_late = make_registration(db, me, make_ticket(db, late))
    r_soon = make_registration(db, me, make_ticket(db, soon))
    make_registration(db, other, make_ticket(db, soon))
    r = client.get("/users/me/registrations", headers=_h(me))
    assert r.status_code == 200
    body = r.json()
    assert [x["id"] for x in body] == [r_soon.id, r_late.id]
    assert body[0]["event_title"] == "Cedo" and body[0]["status"] == "pendente"


def test_my_registrations_status_values(client, db):
    me = _user(db)
    now = datetime.now(UTC)
    t = make_ticket(db)
    make_registration(db, me, t, paid_at=now, price_paid=10)
    make_registration(db, me, t, paid_at=now, used_at=now, price_paid=10)
    statuses = {x["status"] for x in client.get("/users/me/registrations", headers=_h(me)).json()}
    assert statuses == {"pago", "usado"}


def test_my_registrations_requires_login_and_empty(client, db):
    assert client.get("/users/me/registrations").status_code == 401
    assert client.get("/users/me/registrations", headers=_h(_user(db))).json() == []


# ---------- DELETE /registrations/{id} ----------
def test_cancel_free_registration_releases_ticket(client, db):
    me, t = _user(db), make_ticket(db, value=0, quantity=1)
    reg_id = client.post(f"/tickets/{t.id}/registrations", headers=_h(me)).json()["id"]
    assert _sold(db, t) == 1
    assert client.delete(f"/registrations/{reg_id}", headers=_h(me)).status_code == 204
    assert _sold(db, t) == 0
    assert db.scalar(select(Registration).where(Registration.id == reg_id)) is None
    # a vaga voltou: outra pessoa consegue
    assert client.post(f"/tickets/{t.id}/registrations", headers=_h(_user(db))).status_code == 201


def test_cancel_pending_registration_ok(client, db):
    me, t = _user(db), make_ticket(db, value=20)
    reg_id = client.post(f"/tickets/{t.id}/registrations", headers=_h(me)).json()["id"]
    assert client.delete(f"/registrations/{reg_id}", headers=_h(me)).status_code == 204
    assert _sold(db, t) == 0


def test_cancel_other_users_registration_404(client, db):
    t = make_ticket(db, sold=1)
    reg = make_registration(db, _user(db), t)
    assert client.delete(f"/registrations/{reg.id}", headers=_h(_user(db))).status_code == 404
    assert db.get(Registration, reg.id) is not None


def test_cancel_requires_login_and_not_found(client, db):
    assert client.delete("/registrations/1").status_code == 401
    assert client.delete("/registrations/99999999", headers=_h(_user(db))).status_code == 404


def test_cancel_used_paid_or_started_409(client, db):
    me = _user(db)
    now = datetime.now(UTC)
    t = make_ticket(db, sold=3)
    used = make_registration(db, me, t, paid_at=now, used_at=now, price_paid=0)
    paid = make_registration(db, me, t, paid_at=now, price_paid=20)
    started_ev = make_event(db, starts_at=now - timedelta(hours=1), ends_at=now + timedelta(hours=1))
    started = make_registration(db, me, make_ticket(db, started_ev, sold=1))
    for reg in (used, paid, started):
        assert client.delete(f"/registrations/{reg.id}", headers=_h(me)).status_code == 409
    assert _sold(db, t) == 3


def test_sold_never_goes_negative_via_api(client, db):
    me, t = _user(db), make_ticket(db, value=0)
    reg_id = client.post(f"/tickets/{t.id}/registrations", headers=_h(me)).json()["id"]
    client.delete(f"/registrations/{reg_id}", headers=_h(me))
    assert client.delete(f"/registrations/{reg_id}", headers=_h(me)).status_code == 404
    assert db.scalar(select(Ticket.sold).where(Ticket.id == t.id)) == 0
