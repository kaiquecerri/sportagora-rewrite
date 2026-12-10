"""Caixa de saída: e-mail que falha é tentado de novo com espera crescente e depois desiste."""
from datetime import UTC, datetime, timedelta

from app.models import AccountStatus, Notification
from app.services import notifications as svc
from tests.factories import make_user


def _note(db):
    user = make_user(db, status=AccountStatus.ATIVADA)
    svc.notify(db, user.id, "Olá", "Corpo", "/x")
    return db.query(Notification).filter(Notification.user_id == user.id).one()


def test_failed_email_is_retried_later_then_delivered(db, monkeypatch):
    n = _note(db)
    monkeypatch.setattr(svc, "send_email", lambda mail: False)
    assert svc.run_outbox(db) == 1
    db.refresh(n)
    assert n.emailed_at is None and n.email_attempts == 1
    assert timedelta(seconds=30) < n.email_retry_at - datetime.now(UTC) <= timedelta(minutes=1)

    assert svc.run_outbox(db) == 0  # ainda dentro da espera: não tenta
    n.email_retry_at = datetime.now(UTC) - timedelta(seconds=1)
    db.flush()
    monkeypatch.setattr(svc, "send_email", lambda mail: True)  # o servidor voltou
    assert svc.run_outbox(db) == 1
    db.refresh(n)
    assert n.emailed_at is not None and n.email_attempts == 1


def test_gives_up_after_six_failures(db, monkeypatch):
    n = _note(db)
    monkeypatch.setattr(svc, "send_email", lambda mail: False)
    for i in range(1, 7):
        n.email_retry_at = None
        db.flush()
        assert svc.run_outbox(db) == 1
        db.refresh(n)
        assert n.email_attempts == i
        assert (n.emailed_at is None) == (i < 6)
    n.email_retry_at = None
    db.flush()
    assert svc.run_outbox(db) == 0  # desistiu: não volta mais para a fila


def test_backoff_grows(db, monkeypatch):
    n = _note(db)
    monkeypatch.setattr(svc, "send_email", lambda mail: False)
    waits = []
    for _ in range(5):
        n.email_retry_at = None
        db.flush()
        svc.run_outbox(db)
        db.refresh(n)
        waits.append(round((n.email_retry_at - datetime.now(UTC)).total_seconds() / 60))
    assert waits == [1, 5, 15, 60, 180]


def test_plan_expiry_reminder_once(db):
    from app.models import User

    soon = make_user(db, status=AccountStatus.ATIVADA, plan="pro", plan_expires_at=datetime.now(UTC) + timedelta(days=2))
    later = make_user(db, status=AccountStatus.ATIVADA, plan="pro", plan_expires_at=datetime.now(UTC) + timedelta(days=20))
    free = make_user(db, status=AccountStatus.ATIVADA)
    expired = make_user(db, status=AccountStatus.ATIVADA, plan="pro", plan_expires_at=datetime.now(UTC) - timedelta(days=1))
    assert svc.send_plan_expiry_reminders(db) == 1
    assert svc.send_plan_expiry_reminders(db) == 0  # não repete
    got = {u.id for u in db.query(User).join(Notification, Notification.user_id == User.id).filter(Notification.title == svc.PLAN_REMINDER_TITLE)}
    assert got == {soon.id} and later.id not in got and free.id not in got and expired.id not in got


def test_ready_reports_worker_state(client, monkeypatch):
    from app.core.config import settings

    monkeypatch.setattr(settings, "notification_interval_seconds", 60)
    monkeypatch.setattr(svc, "last_tick_at", datetime.now(UTC))
    assert client.get("/health/ready").json()["worker"] == "ok"
    monkeypatch.setattr(svc, "last_tick_at", datetime.now(UTC) - timedelta(hours=1))
    r = client.get("/health/ready")
    assert r.status_code == 503 and r.json()["worker"] == "parado"
