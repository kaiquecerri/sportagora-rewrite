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


class MP:
    def __init__(self):
        self.status, self.amount, self.ref, self.fail = "approved", 30.0, "", None

    def handler(self, request: httpx.Request) -> httpx.Response:
        if self.fail == request.url.path.split("/")[-1] or self.fail == "all":
            return httpx.Response(500)
        if request.url.path == "/checkout/preferences":
            self.ref = json.loads(request.read())["external_reference"]
            return httpx.Response(201, json={"id": "p1", "init_point": "https://mp.test/c"})
        if request.url.path.endswith("/refunds"):
            return httpx.Response(201, json={})
        return httpx.Response(200, json={
            "id": 777, "status": self.status, "external_reference": self.ref, "transaction_amount": self.amount,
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
    return f"/payments/webhook?token={settings.payment_webhook_token}&type=payment&data.id=777"


def test_provider_errors_are_reported_not_crashed(client, db, scene, mp):
    _, _, ticket, guest = scene
    reg = client.post(f"/tickets/{ticket.id}/registrations", headers=_h(guest)).json()
    mp.fail = "preferences"
    assert client.post(f"/registrations/{reg['id']}/payment", headers=_h(guest)).status_code == 502
    mp.fail = None
    client.post(f"/registrations/{reg['id']}/payment", headers=_h(guest))
    mp.fail = "777"
    assert client.post(_hook()).status_code == 503  # o provedor tenta de novo depois
    assert client.post(f"/registrations/{reg['id']}/payment/sync?payment_id=777", headers=_h(guest)).status_code == 502


def test_webhook_input_variants(client, scene, mp):
    assert client.post("/payments/webhook?token=" + settings.payment_webhook_token).status_code == 200
    base = f"/payments/webhook?token={settings.payment_webhook_token}"
    assert client.post(base, json={"type": "payment", "data": {"id": "777"}}).status_code in (200, 503)
    assert client.post(base, json={"type": "merchant_order"}).status_code == 200
    assert client.post(base, content=b"nao-e-json").status_code == 200


def test_sync_rejects_foreign_or_unknown_payment(client, db, scene, mp):
    _, _, ticket, guest = scene
    reg = _reserve_and_checkout(client, ticket, guest)
    mp.ref = "999999"  # referência que não existe
    assert client.post(f"/registrations/{reg['id']}/payment/sync?payment_id=777", headers=_h(guest)).status_code == 409
    mp.ref = ""
    assert client.post(f"/registrations/{reg['id']}/payment/sync?payment_id=777", headers=_h(guest)).status_code == 409
    other = make_user(db, status=AccountStatus.ATIVADA)
    assert client.post(f"/registrations/{reg['id']}/payment/sync?payment_id=777", headers=_h(other)).status_code == 404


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
    mp.fail = "refunds"
    client.post(_hook())
    assert db.query(Payment).one().status == "pago"


def test_refund_failure_at_provider_returns_502(client, db, scene, mp):
    _, _, ticket, guest = scene
    reg = _reserve_and_checkout(client, ticket, guest)
    client.post(_hook())
    mp.fail = "refunds"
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
    mp.amount = 19.9
    client.post("/users/me/plan/checkout", json={"plan": "organizador"}, headers=_h(user))
    r = client.post("/users/me/plan/sync?payment_id=777", headers=_h(user))
    assert r.status_code == 200 and r.json()["plan"]["code"] == "organizador"
    mp.status = "refunded"
    client.post(_hook())
    assert client.get("/users/me/plan", headers=_h(user)).json()["plan"]["code"] == "gratis"


def test_plan_sync_errors(client, db, mp):
    user = make_user(db, status=AccountStatus.ATIVADA, permission=PermissionType.ORGANIZADOR)
    mp.amount = 19.9
    client.post("/users/me/plan/checkout", json={"plan": "organizador"}, headers=_h(user))
    mp.fail = "777"
    assert client.post("/users/me/plan/sync?payment_id=777", headers=_h(user)).status_code == 502
    mp.fail = None
    mp.ref = "123456"
    assert client.post("/users/me/plan/sync?payment_id=777", headers=_h(user)).status_code == 409
    mp.fail = "preferences"
    other = make_user(db, status=AccountStatus.ATIVADA)
    assert client.post("/users/me/plan/checkout", json={"plan": "pro"}, headers=_h(other)).status_code == 502


def test_test_credential_opens_the_sandbox_checkout(monkeypatch):
    import httpx

    from app.services.payment_providers import MercadoPagoProvider

    def handler(request):
        return httpx.Response(
            201, json={"id": "p9", "init_point": "https://mp.test/real", "sandbox_init_point": "https://mp.test/sandbox"}
        )

    provider = MercadoPagoProvider(transport=httpx.MockTransport(handler))
    from datetime import UTC, datetime

    kwargs = {
        "payment_id": 1, "title": "x", "amount": 10, "payer_email": "a@b.com",
        "expires_at": datetime(2030, 1, 1, tzinfo=UTC),
    }
    monkeypatch.setattr(settings, "mp_access_token", "TEST-123")
    assert provider.create_checkout(**kwargs).url == "https://mp.test/sandbox"
    monkeypatch.setattr(settings, "mp_access_token", "APP_USR-123")
    assert provider.create_checkout(**kwargs).url == "https://mp.test/real"
