"""Repasses: saldo por evento (com comissão e prazo), registro pelo admin e visão do organizador."""
from datetime import UTC, datetime, timedelta
from decimal import Decimal

import pytest

from app.core.config import settings
from app.core.security import create_access_token
from app.models import AccountStatus, PermissionType
from tests.factories import make_event, make_registration, make_ticket, make_user


def _h(user):
    return {"Authorization": f"Bearer {create_access_token(user.id)}"}


@pytest.fixture(autouse=True)
def _fee(monkeypatch):
    monkeypatch.setattr(settings, "platform_fee_percent", Decimal(6))
    monkeypatch.setattr(settings, "mp_fee_percent", Decimal(4))  # 6% + 4% = 10% no total
    monkeypatch.setattr(settings, "payout_hold_days", 7)


def _scene(db, ended_days_ago=10, sales=(Decimal(100), Decimal(50))):
    org = make_user(db, status=AccountStatus.ATIVADA, permission=PermissionType.ORGANIZADOR)
    admin = make_user(db, status=AccountStatus.ATIVADA, permission=PermissionType.ADMINISTRADOR)
    end = datetime.now(UTC) - timedelta(days=ended_days_ago)
    event = make_event(db, owner=org, title="Torneio", starts_at=end - timedelta(hours=2), ends_at=end)
    ticket = make_ticket(db, event, value=100, quantity=10)
    now = datetime.now(UTC)
    for price in sales:
        make_registration(db, ticket=ticket, paid_at=now, price_paid=price)
    make_registration(db, ticket=ticket)  # reserva sem pagar: não conta
    return org, admin, event


def _row(client, admin, event_id):
    return next(r for r in client.get("/admin/payouts?limit=100", headers=_h(admin)).json()["items"] if r["event_id"] == event_id)


def test_balance_fee_and_register_payout(client, db):
    org, admin, event = _scene(db)
    org.pix_key = "organizador@pix.com"
    db.flush()
    row = _row(client, admin, event.id)
    assert (Decimal(row["gross"]), Decimal(row["fee"]), Decimal(row["net"]), Decimal(row["balance"])) == (
        Decimal("150.00"), Decimal("15.00"), Decimal("135.00"), Decimal("135.00"))
    assert (Decimal(row["platform_fee"]), Decimal(row["gateway_fee"])) == (Decimal("9.00"), Decimal("6.00"))
    assert row["status"] == "a_pagar" and row["pix_key"] == "organizador@pix.com" and row["organizer_id"] == org.id

    r = client.post("/admin/payouts", json={"event_id": event.id, "amount": "100.00", "note": " Pix 123 "}, headers=_h(admin))
    assert r.status_code == 201 and r.json()["note"] == "Pix 123"
    row = _row(client, admin, event.id)
    assert Decimal(row["paid"]) == Decimal("100.00") and Decimal(row["balance"]) == Decimal("35.00")
    over = client.post("/admin/payouts", json={"event_id": event.id, "amount": "35.01"}, headers=_h(admin))
    assert over.status_code == 409 and "saldo" in over.json()["detail"]
    assert client.post("/admin/payouts", json={"event_id": event.id, "amount": "35.00"}, headers=_h(admin)).status_code == 201
    assert _row(client, admin, event.id)["status"] == "quitado"
    assert [h["amount"] for h in client.get("/admin/payouts/history", headers=_h(admin)).json()["items"]] == ["35.00", "100.00"]
    assert client.get("/admin/payouts?status=a_pagar", headers=_h(admin)).json()["items"] == []
    from app.models import Notification

    assert db.query(Notification).filter(Notification.user_id == org.id, Notification.title == "Repasse enviado").count() == 2


def test_hold_period_blocks_early_payout(client, db):
    _, admin, event = _scene(db, ended_days_ago=2)
    assert _row(client, admin, event.id)["status"] == "aguardando"
    r = client.post("/admin/payouts", json={"event_id": event.id, "amount": "10"}, headers=_h(admin))
    assert r.status_code == 409 and "dias depois" in r.json()["detail"]


def test_refund_after_payout_creates_an_adjustment(client, db):
    from app.models import Registration

    _, admin, event = _scene(db)
    client.post("/admin/payouts", json={"event_id": event.id, "amount": "135.00"}, headers=_h(admin))
    db.query(Registration).filter(Registration.price_paid == 100).delete()  # estorno posterior (a inscrição some)
    db.flush()
    row = _row(client, admin, event.id)
    assert row["status"] == "acerto" and Decimal(row["balance"]) == Decimal("-90.00")
    assert client.post("/admin/payouts", json={"event_id": event.id, "amount": "1"}, headers=_h(admin)).status_code == 409


def test_payout_validation_and_permissions(client, db):
    org, admin, event = _scene(db)
    empty = make_event(db, owner=org)
    assert client.post("/admin/payouts", json={"event_id": empty.id, "amount": "5"}, headers=_h(admin)).status_code == 409
    assert client.post("/admin/payouts", json={"event_id": 999999, "amount": "5"}, headers=_h(admin)).status_code == 404
    assert client.post("/admin/payouts", json={"event_id": event.id, "amount": "0"}, headers=_h(admin)).status_code == 422
    assert client.post("/admin/payouts", json={"event_id": event.id, "amount": "-3"}, headers=_h(admin)).status_code == 422
    for path in ("/admin/payouts", "/admin/payouts/history"):
        assert client.get(path, headers=_h(org)).status_code == 403
    assert client.post("/admin/payouts", json={"event_id": event.id, "amount": "5"}, headers=_h(org)).status_code == 403


def test_organizer_sees_only_own_balances_and_sets_pix(client, db):
    org, admin, event = _scene(db)
    other_org, _, other_event = _scene(db)
    assert client.put("/users/me/pix", json={"pix_key": "  11999998888  "}, headers=_h(org)).status_code == 204
    client.post("/admin/payouts", json={"event_id": event.id, "amount": "50"}, headers=_h(admin))
    data = client.get("/users/me/payouts", headers=_h(org)).json()
    assert data["pix_key"] == "11999998888" and Decimal(data["fee_percent"]) == 10 and Decimal(data["platform_fee_percent"]) == 6 and Decimal(data["gateway_fee_percent"]) == 4 and data["hold_days"] == 7
    assert [e["event_id"] for e in data["events"]] == [event.id]
    assert [p["amount"] for p in data["payouts"]] == ["50.00"]
    assert client.put("/users/me/pix", json={"pix_key": ""}, headers=_h(org)).status_code == 204
    assert client.get("/users/me/payouts", headers=_h(org)).json()["pix_key"] is None
    assert client.get("/users/me/payouts", headers=_h(other_org)).json()["events"][0]["event_id"] == other_event.id
    common = make_user(db, status=AccountStatus.ATIVADA)
    assert client.get("/users/me/payouts", headers=_h(common)).status_code == 403
    assert client.put("/users/me/pix", json={"pix_key": "x"}, headers=_h(common)).status_code == 403


def test_pix_key_is_erased_with_the_account(client, db):
    from app.services import users as users_service

    org = make_user(db, status=AccountStatus.ATIVADA, permission=PermissionType.ORGANIZADOR, pix_key="chave@pix")
    assert users_service.export_data(db, org)["profile"]["pix_key"] == "chave@pix"
    users_service.erase_user(db, org)
    assert org.pix_key is None
