"""Planos de organizador: limite de eventos, compra, renovação e vencimento."""
from datetime import UTC, datetime, timedelta

import pytest

from app.core.security import create_access_token
from app.models import AccountStatus, PermissionType
from tests.factories import make_event, make_user


def _h(user):
    return {"Authorization": f"Bearer {create_access_token(user.id)}"}


@pytest.fixture
def org(db):
    return make_user(db, status=AccountStatus.ATIVADA, permission=PermissionType.ORGANIZADOR)


def _body(i=0):
    start = (datetime.now(UTC) + timedelta(days=10 + i)).isoformat()
    end = (datetime.now(UTC) + timedelta(days=10 + i, hours=2)).isoformat()
    return {
        "title": f"Evento {i}", "description": "Descrição do evento de teste", "sport_id": 1,
        "starts_at": start, "ends_at": end,
        "address": {"uf": "sp", "city": "Barueri", "street": "Rua A"},
    }




def test_catalog_lists_three_plans(client):
    plans = client.get("/plans").json()
    assert [p["code"] for p in plans] == ["gratis", "organizador", "pro"]
    assert plans[0]["max_events"] == 3 and plans[2]["max_events"] is None


def test_free_plan_limits_active_events(client, db, org):
    for _ in range(3):
        make_event(db, owner=org)
    mine = client.get("/users/me/plan", headers=_h(org)).json()
    assert mine["plan"]["code"] == "gratis" and mine["active_events"] == 3
    r = client.post("/events", json=_body(), headers=_h(org))
    assert r.status_code == 409 and "plano" in r.json()["detail"].lower()


def test_finished_events_do_not_count(client, db, org):
    past = datetime.now(UTC) - timedelta(days=5)
    for _ in range(3):
        make_event(db, owner=org, starts_at=past, ends_at=past + timedelta(hours=2))
    assert client.get("/users/me/plan", headers=_h(org)).json()["active_events"] == 0


def test_buying_a_plan_raises_the_limit_and_renews(client, db, org):
    for _ in range(3):
        make_event(db, owner=org)
    checkout = client.post("/users/me/plan/checkout", json={"plan": "organizador"}, headers=_h(org))
    assert checkout.status_code == 200
    again = client.post("/users/me/plan/checkout", json={"plan": "organizador"}, headers=_h(org))
    assert again.json()["payment_id"] == checkout.json()["payment_id"]
    pid = checkout.json()["payment_id"]
    assert client.post(f"/payments/{pid}/simulate", headers=_h(org)).status_code == 204
    mine = client.get("/users/me/plan", headers=_h(org)).json()
    assert mine["plan"]["code"] == "organizador" and mine["plan"]["max_events"] == 20 and mine["expires_at"]
    assert client.post("/events", json=_body(), headers=_h(org)).status_code == 201

    # renovar soma 30 dias ao que restava
    first_expiry = datetime.fromisoformat(mine["expires_at"])
    pid2 = client.post("/users/me/plan/checkout", json={"plan": "organizador"}, headers=_h(org)).json()["payment_id"]
    client.post(f"/payments/{pid2}/simulate", headers=_h(org))
    second = datetime.fromisoformat(client.get("/users/me/plan", headers=_h(org)).json()["expires_at"])
    assert second - first_expiry >= timedelta(days=29)


def test_expired_plan_falls_back_to_free(client, db, org):
    org.plan = "pro"
    org.plan_expires_at = datetime.now(UTC) - timedelta(days=1)
    db.flush()
    for _ in range(3):
        make_event(db, owner=org)
    assert client.get("/users/me/plan", headers=_h(org)).json()["plan"]["code"] == "gratis"
    assert client.post("/events", json=_body(), headers=_h(org)).status_code == 409


def test_pro_has_no_limit_and_admin_is_exempt(client, db, org):
    org.plan = "pro"
    org.plan_expires_at = datetime.now(UTC) + timedelta(days=10)
    db.flush()
    for _ in range(5):
        make_event(db, owner=org)
    assert client.post("/events", json=_body(), headers=_h(org)).status_code == 201
    admin = make_user(db, status=AccountStatus.ATIVADA, permission=PermissionType.ADMINISTRADOR)
    for _ in range(4):
        make_event(db, owner=admin)
    assert client.post("/events", json=_body(1), headers=_h(admin)).status_code == 201


def test_cannot_buy_free_or_unknown_plan_and_needs_login(client, org):
    assert client.post("/users/me/plan/checkout", json={"plan": "gratis"}, headers=_h(org)).status_code == 404
    assert client.post("/users/me/plan/checkout", json={"plan": "xyz"}, headers=_h(org)).status_code == 404
    assert client.post("/users/me/plan/checkout", json={"plan": "pro"}).status_code == 401
    assert client.get("/users/me/plan").status_code == 401
