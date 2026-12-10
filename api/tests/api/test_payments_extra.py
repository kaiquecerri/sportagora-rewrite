"""Casos de borda de pagamentos e planos: falhas do provedor, estornos vindos de fora, expiração."""
import json
from datetime import UTC, datetime, timedelta

import httpx
import pytest

from app.core.config import settings
from app.core.security import create_access_token
from app.models import AccountStatus, Payment, PermissionType, Registration
from app.services import payment_providers, payments
from tests.factories import make_event, make_ticket, make_user


def _h(user):
    return {"Authorization": f"Bearer {create_access_token(user.id)}"}


_STATUS = {"approved": "processed", "pending": "created", "refunded": "refunded", "rejected": "failed", "cancelled": "canceled"}


class MP:
    def __init__(self):
        self.status, self.amount, self.ref, self.fail = "approved", "30.00", "", None

    def handler(self, request: httpx.Request) -> httpx.Response:
        if self.fail == request.url.path.split("/")[-1] or self.fail == "all":
            return httpx.Response(500)
        if request.method == "POST" and request.url.path == "/v1/orders":
            self.ref = json.loads(request.read())["external_reference"]
            return httpx.Response(201, json={"id": "ORD1", "checkout_url": "https://mp.test/c"})
        if request.url.path.endswith("/refund"):
            return httpx.Response(201, json={})
        return httpx.Response(200, json={
            "id": "ORD1", "status": _STATUS[self.status], "external_reference": self.ref, "total_amount": self.amount,
        })


@pytest.fixture
def mp(monkeypatch):
    fake = MP()
    provider = payment_providers.MercadoPagoProvider(transport=httpx.MockTransport(fake.handler))
    monkeypatch.setattr(settings, "payment_provider", "mercadopago")
    monkeypatch.setattr(payment_providers, "get_provider", lambda: provider)
    return fake


@pytest.fixture
def scene(db):
    owner = make_user(db, status=AccountStatus.ATIVADA, permission=PermissionType.ORGANIZADOR)
    event = make_event(db, owner=owner)
    ticket = make_ticket(db, event, value=30, quantity=3)
    guest = make_user(db, status=AccountStatus.ATIVADA)
    return owner, event, ticket, guest


def _reserve_and_checkout(client, ticket, guest):
    reg = client.post(f"/tickets/{ticket.id}/registrations", headers=_h(guest)).json()
    client.post(f"/registrations/{reg['id']}/payment", headers=_h(guest))
    return reg


def _hook(status_only=True):
    return f"/payments/webhook?token={settings.payment_webhook_token}&type=order&data.id=ORD1"


def test_provider_errors_are_reported_not_crashed(client, db, scene, mp):
    _, _, ticket, guest = scene
    reg = client.post(f"/tickets/{ticket.id}/registrations", headers=_h(guest)).json()
    mp.fail = "orders"
    assert client.post(f"/registrations/{reg['id']}/payment", headers=_h(guest)).status_code == 502
    mp.fail = None
    client.post(f"/registrations/{reg['id']}/payment", headers=_h(guest))
    mp.fail = "ORD1"
    assert client.post(_hook()).status_code == 503  # o provedor tenta de novo depois
    assert client.post(f"/registrations/{reg['id']}/payment/sync", headers=_h(guest)).status_code == 502


def test_webhook_input_variants(client, scene, mp):
    assert client.post("/payments/webhook?token=" + settings.payment_webhook_token).status_code == 200
    base = f"/payments/webhook?token={settings.payment_webhook_token}"
    assert client.post(base, json={"type": "order", "data": {"id": "ORD1"}}).status_code in (200, 503)
    assert client.post(base, json={"type": "merchant_order"}).status_code == 200
    assert client.post(base, content=b"nao-e-json").status_code == 200


def test_sync_needs_our_own_payment(client, db, scene, mp):
    _, _, ticket, guest = scene
    reg = client.post(f"/tickets/{ticket.id}/registrations", headers=_h(guest)).json()
    # ainda não existe cobrança desta inscrição
    assert client.post(f"/registrations/{reg['id']}/payment/sync", headers=_h(guest)).status_code == 409
    client.post(f"/registrations/{reg['id']}/payment", headers=_h(guest))
    other = make_user(db, status=AccountStatus.ATIVADA)
    assert client.post(f"/registrations/{reg['id']}/payment/sync", headers=_h(other)).status_code == 404
    # o provedor responde com outra referência: nada é liberado
    mp.ref = "999999"
    r = client.post(f"/registrations/{reg['id']}/payment/sync", headers=_h(guest))
    assert r.status_code == 200 and r.json()["status"] == "pendente"


def test_refund_made_at_the_provider_releases_the_ticket(client, db, scene, mp):
    _, _, ticket, guest = scene
    reg = _reserve_and_checkout(client, ticket, guest)
    client.post(_hook())  # aprovado
    mp.status = "refunded"
    client.post(_hook())
    assert db.get(Registration, reg["id"]) is None
    db.refresh(ticket)
    assert ticket.sold == 0
    assert db.query(Payment).filter(Payment.status == "estornado").count() == 1


def test_rejected_payment_marks_failed_and_can_be_retried(client, db, scene, mp):
    _, _, ticket, guest = scene
    reg = _reserve_and_checkout(client, ticket, guest)
    mp.status = "rejected"
    client.post(_hook())
    assert db.query(Payment).filter(Payment.status == "falhou").count() == 1
    again = client.post(f"/registrations/{reg['id']}/payment", headers=_h(guest))
    assert again.status_code == 200  # nova tentativa cria nova cobrança


def test_payment_after_reservation_expired_is_refunded_automatically(client, db, scene, mp):
    _, _, ticket, guest = scene
    reg = _reserve_and_checkout(client, ticket, guest)
    row = db.get(Registration, reg["id"])
    row.created_at = datetime.now(UTC) - timedelta(minutes=settings.payment_hold_minutes + 5)
    db.flush()
    payments.release_expired(db)
    mp.status = "approved"
    client.post(_hook())
    pay = db.query(Payment).one()
    assert pay.status == "estornado" and pay.registration_id is None


def test_orphan_payment_stays_paid_when_refund_fails(client, db, scene, mp):
    _, _, ticket, guest = scene
    reg = _reserve_and_checkout(client, ticket, guest)
    db.get(Registration, reg["id"]).created_at = datetime.now(UTC) - timedelta(hours=2)
    db.flush()
    payments.release_expired(db)
    mp.fail = "refund"
    client.post(_hook())
    assert db.query(Payment).one().status == "pago"


def test_refund_failure_at_provider_returns_502(client, db, scene, mp):
    _, _, ticket, guest = scene
    reg = _reserve_and_checkout(client, ticket, guest)
    client.post(_hook())
    mp.fail = "refund"
    assert client.delete(f"/registrations/{reg['id']}", headers=_h(guest)).status_code == 502
    assert client.post(f"/registrations/{reg['id']}/refund", headers=_h(guest)).status_code == 502


def test_simulate_unknown_payment_is_404(client, db, scene):
    _, _, _, guest = scene
    assert client.post("/payments/999999/simulate", headers=_h(guest)).status_code == 404


def test_simulate_unavailable_with_real_provider(client, db, scene, mp):
    _, _, _, guest = scene
    assert client.post("/payments/1/simulate", headers=_h(guest)).status_code == 409


def test_fake_provider_has_no_remote_lookup():
    from app.core.exceptions import PaymentProviderError

    with pytest.raises(PaymentProviderError):
        payment_providers.FakeProvider().fetch("1")


# ---------- planos ----------
def test_plan_payment_sync_and_provider_refund_revokes(client, db, mp):
    user = make_user(db, status=AccountStatus.ATIVADA, permission=PermissionType.ORGANIZADOR)
    mp.amount = "19.90"
    client.post("/users/me/plan/checkout", json={"plan": "organizador"}, headers=_h(user))
    r = client.post("/users/me/plan/sync", headers=_h(user))
    assert r.status_code == 200 and r.json()["plan"]["code"] == "organizador"
    mp.status = "refunded"
    client.post(_hook())
    assert client.get("/users/me/plan", headers=_h(user)).json()["plan"]["code"] == "gratis"


def test_plan_sync_errors(client, db, mp):
    user = make_user(db, status=AccountStatus.ATIVADA, permission=PermissionType.ORGANIZADOR)
    mp.amount = "19.90"
    client.post("/users/me/plan/checkout", json={"plan": "organizador"}, headers=_h(user))
    mp.fail = "ORD1"
    assert client.post("/users/me/plan/sync", headers=_h(user)).status_code == 502
    mp.fail = None
    nobody = make_user(db, status=AccountStatus.ATIVADA)
    assert client.post("/users/me/plan/sync", headers=_h(nobody)).status_code == 409  # nunca comprou
    mp.fail = "orders"
    other = make_user(db, status=AccountStatus.ATIVADA)
    assert client.post("/users/me/plan/checkout", json={"plan": "pro"}, headers=_h(other)).status_code == 502


def test_order_payload_and_status_mapping():
    from app.services.payment_providers import _order_status

    seen = {}

    def handler(request):
        seen.update(json.loads(request.read()))
        return httpx.Response(201, json={"id": "ORD9", "checkout_url": "https://mp.test/checkout?order_id=ORD9"})

    provider = payment_providers.MercadoPagoProvider(transport=httpx.MockTransport(handler))
    checkout = provider.create_checkout(
        payment_id=5, title="Jogo", amount=10, payer_email="a@b.com",
        expires_at=datetime.now(UTC) + timedelta(minutes=45),
    )
    assert checkout.ref == "ORD9" and checkout.url.endswith("order_id=ORD9")
    assert seen["total_amount"] == "10.00" and seen["items"][0]["unit_price"] == "10.00"
    assert seen["expiration_time"].startswith("PT") and seen["expiration_time"].endswith("M")
    assert "payer" not in seen and seen["external_reference"] == "5"
    assert [_order_status(x) for x in ("processed", "refunded", "canceled", "failed", "created", "processing")] == [
        "approved", "refunded", "cancelled", "rejected", "pending", "pending",
    ]
