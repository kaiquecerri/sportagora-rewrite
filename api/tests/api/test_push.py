"""Web push: inscrição, envio, limpeza de inscrições mortas."""
from datetime import UTC, datetime, timedelta

import pytest

from app.core.config import settings
from app.core.security import create_access_token
from app.models import AccountStatus, Notification, PushSubscription
from app.services import notifications as notif
from app.services import push as push_service
from tests.factories import make_user

SUB = {"endpoint": "https://push.example.com/abc", "keys": {"p256dh": "k", "auth": "a"}}


def _h(user):
    return {"Authorization": f"Bearer {create_access_token(user.id)}"}


@pytest.fixture
def vapid(monkeypatch):
    monkeypatch.setattr(settings, "vapid_public_key", "PUB")
    monkeypatch.setattr(settings, "vapid_private_key", "PRIV")


def test_config_404_when_disabled_and_ok_when_enabled(client, monkeypatch):
    monkeypatch.setattr(settings, "vapid_public_key", "")
    assert client.get("/push/config").status_code == 404
    monkeypatch.setattr(settings, "vapid_public_key", "PUB")
    monkeypatch.setattr(settings, "vapid_private_key", "PRIV")
    assert client.get("/push/config").json() == {"public_key": "PUB"}


def test_subscribe_validates_and_is_idempotent(client, db):
    user = make_user(db, status=AccountStatus.ATIVADA)
    assert client.post("/push/subscribe", json=SUB).status_code == 401
    bad = {**SUB, "endpoint": "http://inseguro.example.com/x"}
    assert client.post("/push/subscribe", json=bad, headers=_h(user)).status_code == 422
    for _ in range(2):
        assert client.post("/push/subscribe", json=SUB, headers=_h(user)).status_code == 204
    assert db.query(PushSubscription).filter_by(user_id=user.id).count() == 1
    assert client.post("/push/unsubscribe", json={"endpoint": SUB["endpoint"]}, headers=_h(user)).status_code == 204
    assert db.query(PushSubscription).count() == 0


def test_subscription_limit_per_user(db):
    user = make_user(db, status=AccountStatus.ATIVADA)
    for i in range(push_service.MAX_PER_USER + 3):
        push_service.subscribe(db, user.id, f"https://p.example.com/{i}", "k", "a")
    assert db.query(PushSubscription).filter_by(user_id=user.id).count() == push_service.MAX_PER_USER


def test_run_push_sends_marks_and_prunes_dead(db, vapid, monkeypatch):
    user = make_user(db, status=AccountStatus.ATIVADA)
    push_service.subscribe(db, user.id, "https://p.example.com/ok", "k", "a")
    push_service.subscribe(db, user.id, "https://p.example.com/dead", "k", "a")
    notif.notify(db, user.id, "Oi", "Corpo", "/x")
    sent = []

    def fake(sub, payload):
        sent.append((sub.endpoint, payload["url"]))
        return sub.endpoint.endswith("ok") or None if not sub.endpoint.endswith("dead") else False

    monkeypatch.setattr(push_service, "_send", fake)
    assert push_service.run_push(db, datetime.now(UTC)) == 1
    assert {e for e, _ in sent} == {"https://p.example.com/ok", "https://p.example.com/dead"}
    assert [s.endpoint for s in db.query(PushSubscription)] == ["https://p.example.com/ok"]
    assert push_service.run_push(db, datetime.now(UTC)) == 0  # já enviada


def test_run_push_off_without_keys_and_skips_old(db, monkeypatch):
    user = make_user(db, status=AccountStatus.ATIVADA)
    notif.notify(db, user.id, "Oi", "Corpo")
    assert push_service.run_push(db, datetime.now(UTC)) == 0  # desligado
    monkeypatch.setattr(settings, "vapid_public_key", "PUB")
    monkeypatch.setattr(settings, "vapid_private_key", "PRIV")
    n = db.query(Notification).one()
    n.created_at = datetime.now(UTC) - timedelta(hours=5)
    db.flush()
    assert push_service.run_push(db, datetime.now(UTC)) == 0  # velha demais


def test_send_handles_webpush_outcomes(monkeypatch, vapid):
    import pywebpush

    sub = PushSubscription(user_id=1, endpoint="https://p.example.com/x", p256dh="k", auth="a")

    class Resp:
        def __init__(self, code):
            self.status_code = code

    monkeypatch.setattr(pywebpush, "webpush", lambda **kw: None)
    assert push_service._send(sub, {}) is True

    def gone(**kw):
        raise pywebpush.WebPushException("gone", response=Resp(410))

    monkeypatch.setattr(pywebpush, "webpush", gone)
    assert push_service._send(sub, {}) is False

    def flaky(**kw):
        raise pywebpush.WebPushException("boom", response=Resp(500))

    monkeypatch.setattr(pywebpush, "webpush", flaky)
    assert push_service._send(sub, {}) is None

    def crash(**kw):
        raise RuntimeError("x")

    monkeypatch.setattr(pywebpush, "webpush", crash)
    assert push_service._send(sub, {}) is None
