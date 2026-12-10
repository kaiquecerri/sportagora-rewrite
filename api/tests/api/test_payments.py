"""Pagamento de ingressos: reserva, checkout, confirmação, estorno e expiração."""
from datetime import UTC, datetime, timedelta
from decimal import Decimal

import httpx
import pytest
from sqlalchemy import select

from app.core.config import settings
from app.core.security import create_access_token
from app.models import AccountStatus, Payment, PermissionType, Registration
from app.services import payment_providers
from tests.factories import make_event, make_ticket, make_user


def _h(user):
    return {"Authorization": f"Bearer {create_access_token(user.id)}"}


@pytest.fixture
def scene(db):
    owner = make_user(db, status=AccountStatus.ATIVADA, permission=PermissionType.ORGANIZADOR)
    event = make_event(db, owner=owner)
    ticket = make_ticket(db, event, value=30, quantity=3)
    guest = make_user(db, status=AccountStatus.ATIVADA)
    return owner, event, ticket, guest


def _reserve(client, ticket, guest):
    r = client.post(f"/tickets/{ticket.id}/registrations", headers=_h(guest))
    assert r.status_code == 201
    return r.json()


def test_paid_ticket_flow_with_fake_provider(client, db, scene):
    _, _, ticket, guest = scene
    reg = _reserve(client, ticket, guest)
    assert reg["status"] == "pendente" and reg["needs_payment"] and reg["code"] is None and reg["pay_until"]
    checkout = client.post(f"/registrations/{reg['id']}/payment", headers=_h(guest))
    assert checkout.status_code == 200 and "/pay/fake/" in checkout.json()["checkout_url"]
    # chamar de novo reaproveita a mesma cobrança
    again = client.post(f"/registrations/{reg['id']}/payment", headers=_h(guest))
    assert again.json()["payment_id"] == checkout.json()["payment_id"]
    assert client.post(f"/payments/{checkout.json()['payment_id']}/simulate", headers=_h(guest)).status_code == 204
    mine = client.get("/users/me/registrations", headers=_h(guest)).json()[0]
    assert mine["status"] == "pago" and mine["code"] and Decimal(mine["price_paid"]) == 30
    assert client.post(f"/registrations/{reg['id']}/payment", headers=_h(guest)).status_code == 409


def test_cannot_pay_someone_elses_registration(client, db, scene):
    _, _, ticket, guest = scene
    other = make_user(db, status=AccountStatus.ATIVADA)
    reg = _reserve(client, ticket, guest)
    assert client.post(f"/registrations/{reg['id']}/payment", headers=_h(other)).status_code == 404


def test_expired_reservation_returns_stock(client, db, scene):
    _, _, ticket, guest = scene
    reg = _reserve(client, ticket, guest)
    row = db.get(Registration, reg["id"])
    row.created_at = datetime.now(UTC) - timedelta(minutes=settings.payment_hold_minutes + 1)
    db.flush()
    # uma nova inscrição libera a reserva vencida e consegue vaga
    other = make_user(db, status=AccountStatus.ATIVADA)
    assert client.post(f"/tickets/{ticket.id}/registrations", headers=_h(other)).status_code == 201
    db.refresh(ticket)
    assert ticket.sold == 1
    assert client.post(f"/registrations/{reg['id']}/payment", headers=_h(guest)).status_code == 404


def test_participant_refund_before_deadline_and_not_after(client, db, scene):
    _, event, ticket, guest = scene
    reg = _reserve(client, ticket, guest)
    pid = client.post(f"/registrations/{reg['id']}/payment", headers=_h(guest)).json()["payment_id"]
    client.post(f"/payments/{pid}/simulate", headers=_h(guest))
    assert client.delete(f"/registrations/{reg['id']}", headers=_h(guest)).status_code == 204
    pay = db.get(Payment, pid)
    db.refresh(pay)
    assert pay.status == "estornado" and pay.registration_id is None
    db.refresh(ticket)
    assert ticket.sold == 0

    # perto do evento o participante não cancela sozinho
    event.starts_at = datetime.now(UTC) + timedelta(hours=2)
    event.ends_at = event.starts_at + timedelta(hours=2)
    db.flush()
    reg2 = _reserve(client, ticket, guest)
    pid2 = client.post(f"/registrations/{reg2['id']}/payment", headers=_h(guest)).json()["payment_id"]
    client.post(f"/payments/{pid2}/simulate", headers=_h(guest))
    assert client.delete(f"/registrations/{reg2['id']}", headers=_h(guest)).status_code == 409


def test_organizer_can_refund_anytime_but_strangers_cannot(client, db, scene):
    owner, event, ticket, guest = scene
    event.starts_at = datetime.now(UTC) + timedelta(hours=1)
    event.ends_at = event.starts_at + timedelta(hours=2)
    db.flush()
    reg = _reserve(client, ticket, guest)
    pid = client.post(f"/registrations/{reg['id']}/payment", headers=_h(guest)).json()["payment_id"]
    client.post(f"/payments/{pid}/simulate", headers=_h(guest))
    stranger = make_user(db, status=AccountStatus.ATIVADA, permission=PermissionType.ORGANIZADOR)
    assert client.post(f"/registrations/{reg['id']}/refund", headers=_h(stranger)).status_code == 404
    assert client.post(f"/registrations/{reg['id']}/refund", headers=_h(owner)).status_code == 204


def test_used_ticket_cannot_be_refunded(client, db, scene):
    owner, event, ticket, guest = scene
    reg = _reserve(client, ticket, guest)
    pid = client.post(f"/registrations/{reg['id']}/payment", headers=_h(guest)).json()["payment_id"]
    client.post(f"/payments/{pid}/simulate", headers=_h(guest))
    code = client.get("/users/me/registrations", headers=_h(guest)).json()[0]["code"]
    assert client.post(f"/events/{event.id}/check-in", json={"code": code}, headers=_h(owner)).status_code == 200
    assert client.post(f"/registrations/{reg['id']}/refund", headers=_h(owner)).status_code == 409


# ---------- Mercado Pago (API simulada por MockTransport) ----------
class _MP:
    def __init__(self):
        self.calls = []
        self.status = "approved"
        self.amount = 30.0
        self.ref = ""

    def handler(self, request: httpx.Request) -> httpx.Response:
        self.calls.append((request.method, request.url.path))
        if request.url.path == "/checkout/preferences":
            body = request.read().decode()
            assert "BRL" in body and "notification_url" in body
            import json

            self.ref = json.loads(body)["external_reference"]
            return httpx.Response(201, json={"id": "pref-1", "init_point": "https://mp.test/checkout/pref-1"})
        if request.url.path.startswith("/v1/payments/") and request.url.path.endswith("/refunds"):
            return httpx.Response(201, json={})
        if request.url.path.startswith("/v1/payments/"):
            return httpx.Response(200, json={
                "id": 999, "status": self.status, "external_reference": self.ref, "transaction_amount": self.amount,
            })
        return httpx.Response(404)


@pytest.fixture
def mp(monkeypatch):
    fake = _MP()
    provider = payment_providers.MercadoPagoProvider(transport=httpx.MockTransport(fake.handler))
    monkeypatch.setattr(settings, "payment_provider", "mercadopago")
    monkeypatch.setattr(settings, "mp_access_token", "TEST-123")
    monkeypatch.setattr(payment_providers, "get_provider", lambda: provider)
    return fake


def test_mercadopago_checkout_webhook_and_refund(client, db, scene, mp):
    _, _, ticket, guest = scene
    reg = _reserve(client, ticket, guest)
    checkout = client.post(f"/registrations/{reg['id']}/payment", headers=_h(guest)).json()
    assert checkout["checkout_url"] == "https://mp.test/checkout/pref-1"
    # webhook com token errado é rejeitado; com o certo, o servidor CONSULTA o provedor
    assert client.post("/payments/webhook?token=errado&type=payment&data.id=999").status_code == 401
    url = f"/payments/webhook?token={settings.payment_webhook_token}&type=payment&data.id=999"
    assert client.post(url).status_code == 200
    assert client.get("/users/me/registrations", headers=_h(guest)).json()[0]["status"] == "pago"
    assert client.post(url).status_code == 200  # idempotente
    assert client.delete(f"/registrations/{reg['id']}", headers=_h(guest)).status_code == 204
    assert ("POST", "/v1/payments/999/refunds") in mp.calls


def test_webhook_ignores_wrong_amount_and_pending(client, db, scene, mp):
    _, _, ticket, guest = scene
    reg = _reserve(client, ticket, guest)
    client.post(f"/registrations/{reg['id']}/payment", headers=_h(guest))
    url = f"/payments/webhook?token={settings.payment_webhook_token}&type=payment&data.id=999"
    mp.amount = 1.0  # valor diferente do cobrado
    client.post(url)
    assert client.get("/users/me/registrations", headers=_h(guest)).json()[0]["status"] == "pendente"
    mp.amount, mp.status = 30.0, "pending"
    client.post(url)
    assert client.get("/users/me/registrations", headers=_h(guest)).json()[0]["status"] == "pendente"


def test_sync_after_checkout_return(client, db, scene, mp):
    _, _, ticket, guest = scene
    reg = _reserve(client, ticket, guest)
    client.post(f"/registrations/{reg['id']}/payment", headers=_h(guest))
    r = client.post(f"/registrations/{reg['id']}/payment/sync?payment_id=999", headers=_h(guest))
    assert r.status_code == 200 and r.json()["status"] == "pago"


def test_provider_failure_on_refund_changes_nothing(client, db, scene, monkeypatch):
    _, _, ticket, guest = scene
    reg = _reserve(client, ticket, guest)
    pid = client.post(f"/registrations/{reg['id']}/payment", headers=_h(guest)).json()["payment_id"]
    client.post(f"/payments/{pid}/simulate", headers=_h(guest))

    def boom(self, _):
        from app.core.exceptions import PaymentProviderError

        raise PaymentProviderError("fora do ar")

    monkeypatch.setattr(payment_providers.FakeProvider, "refund", boom)
    assert client.delete(f"/registrations/{reg['id']}", headers=_h(guest)).status_code == 502
    assert db.scalar(select(Registration).where(Registration.id == reg["id"])) is not None
