"""Rotas de ingressos: GET/POST /events/{id}/tickets e PATCH /tickets/{id}."""
from datetime import UTC, datetime, timedelta
from decimal import Decimal

import pytest

from app.core.security import create_access_token
from app.models import AccountStatus, PermissionType
from tests.factories import make_event, make_ticket, make_user

C, O, A = PermissionType.COMUM, PermissionType.ORGANIZADOR, PermissionType.ADMINISTRADOR


def _user(db, permission=O):
    return make_user(db, status=AccountStatus.ATIVADA, permission=permission)


def _h(user):
    return {"Authorization": f"Bearer {create_access_token(user.id)}"}


def _ended(db, owner):
    now = datetime.now(UTC)
    return make_event(db, owner=owner, starts_at=now - timedelta(days=2), ends_at=now - timedelta(days=1))


BODY = {"name": "Inteira", "value": "25.50", "quantity": 100}


# ---------- GET /events/{id}/tickets ----------
def test_list_tickets_public(client, db):
    ev = make_event(db)
    t1 = make_ticket(db, ev, name="Inteira")
    t2 = make_ticket(db, ev, name="Meia", value=10, sold=3)
    make_ticket(db)  # de outro evento
    r = client.get(f"/events/{ev.id}/tickets")
    assert r.status_code == 200
    body = r.json()
    assert [t["id"] for t in body] == [t1.id, t2.id]
    assert body[1]["available"] == 7


def test_list_tickets_event_not_found_or_inactive(client, db):
    assert client.get("/events/99999999/tickets").status_code == 404
    ev = make_event(db, active=False)
    assert client.get(f"/events/{ev.id}/tickets").status_code == 404


# ---------- POST /events/{id}/tickets ----------
def test_create_ticket_ok(client, db):
    org = _user(db)
    ev = make_event(db, owner=org)
    r = client.post(f"/events/{ev.id}/tickets", json=BODY, headers=_h(org))
    assert r.status_code == 201
    body = r.json()
    assert body["event_id"] == ev.id
    assert Decimal(body["value"]) == Decimal("25.50")
    assert body["sold"] == 0 and body["available"] == 100


def test_create_ticket_free_ok(client, db):
    org = _user(db)
    ev = make_event(db, owner=org)
    r = client.post(f"/events/{ev.id}/tickets", json={**BODY, "value": 0}, headers=_h(org))
    assert r.status_code == 201


def test_create_ticket_permissions(client, db):
    ev = make_event(db, owner=_user(db))
    url = f"/events/{ev.id}/tickets"
    assert client.post(url, json=BODY).status_code == 401
    assert client.post(url, json=BODY, headers=_h(_user(db, C))).status_code == 403
    assert client.post(url, json=BODY, headers=_h(_user(db))).status_code == 403  # outro organizador
    assert client.post(url, json=BODY, headers=_h(_user(db, A))).status_code == 201


def test_create_ticket_event_not_found_404(client, db):
    assert client.post("/events/99999999/tickets", json=BODY, headers=_h(_user(db))).status_code == 404


def test_create_ticket_ended_event_409(client, db):
    org = _user(db)
    ev = _ended(db, org)
    assert client.post(f"/events/{ev.id}/tickets", json=BODY, headers=_h(org)).status_code == 409


@pytest.mark.parametrize(
    "override",
    [
        {"name": ""},
        {"name": "x" * 31},
        {"value": -1},
        {"value": "10.999"},
        {"quantity": 0},
        {"quantity": 100_001},
        {"sold": 5},
        {"event_id": 1},
    ],
)
def test_create_ticket_invalid_422(client, db, override):
    org = _user(db)
    ev = make_event(db, owner=org)
    r = client.post(f"/events/{ev.id}/tickets", json={**BODY, **override}, headers=_h(org))
    assert r.status_code == 422


# ---------- PATCH /tickets/{id} ----------
def test_patch_ticket_ok(client, db):
    org = _user(db)
    t = make_ticket(db, make_event(db, owner=org), sold=4)
    r = client.patch(f"/tickets/{t.id}", json={"value": "30", "quantity": 50}, headers=_h(org))
    assert r.status_code == 200
    assert Decimal(r.json()["value"]) == 30 and r.json()["quantity"] == 50
    assert r.json()["sold"] == 4  # intacto


def test_patch_quantity_below_sold_422(client, db):
    org = _user(db)
    t = make_ticket(db, make_event(db, owner=org), sold=5, quantity=10)
    assert client.patch(f"/tickets/{t.id}", json={"quantity": 4}, headers=_h(org)).status_code == 422
    assert client.patch(f"/tickets/{t.id}", json={"quantity": 5}, headers=_h(org)).status_code == 200


def test_patch_ticket_cannot_set_sold(client, db):
    org = _user(db)
    t = make_ticket(db, make_event(db, owner=org))
    assert client.patch(f"/tickets/{t.id}", json={"sold": 0}, headers=_h(org)).status_code == 422


def test_patch_ticket_permissions_and_not_found(client, db):
    t = make_ticket(db, make_event(db, owner=_user(db)))
    url = f"/tickets/{t.id}"
    assert client.patch(url, json={"name": "Novo"}).status_code == 401
    assert client.patch(url, json={"name": "Novo"}, headers=_h(_user(db, C))).status_code == 403
    assert client.patch(url, json={"name": "Novo"}, headers=_h(_user(db))).status_code == 403
    assert client.patch(url, json={"name": "Novo"}, headers=_h(_user(db, A))).status_code == 200
    assert client.patch("/tickets/99999999", json={"name": "x"}, headers=_h(_user(db))).status_code == 404


def test_patch_ticket_ended_event_409(client, db):
    org = _user(db)
    t = make_ticket(db, _ended(db, org))
    assert client.patch(f"/tickets/{t.id}", json={"name": "Tarde"}, headers=_h(org)).status_code == 409


def test_patch_ticket_inactive_event_404(client, db):
    org = _user(db)
    t = make_ticket(db, make_event(db, owner=org, active=False))
    assert client.patch(f"/tickets/{t.id}", json={"name": "x"}, headers=_h(org)).status_code == 404
