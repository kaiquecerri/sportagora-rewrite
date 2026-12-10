"""Notificações no site, e-mails em segundo plano e lembretes."""
from datetime import UTC, datetime, timedelta

import pytest

from app.core.security import create_access_token
from app.models import AccountStatus, Notification, PermissionType
from app.services import mailer
from app.services import notifications as svc
from tests.factories import make_event, make_ticket, make_user


def _h(user):
    return {"Authorization": f"Bearer {create_access_token(user.id)}"}


@pytest.fixture(autouse=True)
def _clean_outbox():
    mailer.outbox.clear()


@pytest.fixture
def scene(db):
    owner = make_user(db, status=AccountStatus.ATIVADA, permission=PermissionType.ORGANIZADOR)
    event = make_event(db, owner=owner)
    ticket = make_ticket(db, event, value=0, quantity=5)
    guest = make_user(db, status=AccountStatus.ATIVADA, name="Maria Silva")
    return owner, event, ticket, guest


def test_free_registration_notifies_and_emails(client, db, scene):
    _, _, ticket, guest = scene
    client.post(f"/tickets/{ticket.id}/registrations", headers=_h(guest))
    data = client.get("/users/me/notifications", headers=_h(guest)).json()
    assert data["unread"] == 1 and data["items"][0]["title"] == "Inscrição confirmada"
    assert mailer.outbox == []  # e-mail só sai pela caixa de saída (segundo plano)
    assert svc.run_outbox(db) == 1
    assert len(mailer.outbox) == 1 and mailer.outbox[0].to == guest.email
    assert svc.run_outbox(db) == 0  # não envia duas vezes


def test_mark_read_and_privacy(client, db, scene):
    _, _, ticket, guest = scene
    other = make_user(db, status=AccountStatus.ATIVADA)
    client.post(f"/tickets/{ticket.id}/registrations", headers=_h(guest))
    nid = client.get("/users/me/notifications", headers=_h(guest)).json()["items"][0]["id"]
    # outra pessoa não consegue marcar a notificação alheia
    client.post(f"/users/me/notifications/{nid}/read", headers=_h(other))
    assert client.get("/users/me/notifications", headers=_h(guest)).json()["unread"] == 1
    assert client.get("/users/me/notifications", headers=_h(other)).json()["items"] == []
    assert client.post(f"/users/me/notifications/{nid}/read", headers=_h(guest)).status_code == 204
    assert client.get("/users/me/notifications", headers=_h(guest)).json()["unread"] == 0
    assert client.get("/users/me/notifications").status_code == 401


def test_deactivating_event_notifies_registrants_not_owner(client, db, scene):
    owner, event, ticket, guest = scene
    client.post(f"/tickets/{ticket.id}/registrations", headers=_h(guest))
    assert client.delete(f"/events/{event.id}", headers=_h(owner)).status_code == 204
    titles = [n["title"] for n in client.get("/users/me/notifications", headers=_h(guest)).json()["items"]]
    assert any(t.startswith("Evento cancelado") for t in titles)
    assert client.get("/users/me/notifications", headers=_h(owner)).json()["items"] == []


def test_editing_event_time_notifies_registrants(client, db, scene):
    owner, event, ticket, guest = scene
    client.post(f"/tickets/{ticket.id}/registrations", headers=_h(guest))
    new_start = datetime.now(UTC) + timedelta(days=9)
    body = {"starts_at": new_start.isoformat(), "ends_at": (new_start + timedelta(hours=2)).isoformat()}
    assert client.patch(f"/events/{event.id}", json=body, headers=_h(owner)).status_code == 200
    titles = [n["title"] for n in client.get("/users/me/notifications", headers=_h(guest)).json()["items"]]
    assert any(t.startswith("Evento alterado") for t in titles)
    # editar só o título não incomoda ninguém
    before = len(titles)
    client.patch(f"/events/{event.id}", json={"title": "Novo título"}, headers=_h(owner))
    assert len(client.get("/users/me/notifications", headers=_h(guest)).json()["items"]) == before


def test_reminder_is_sent_once_for_events_in_the_next_24h(client, db, scene):
    _, event, ticket, guest = scene
    client.post(f"/tickets/{ticket.id}/registrations", headers=_h(guest))
    assert svc.send_reminders(db) == 0  # evento só daqui a 7 dias
    event.starts_at = datetime.now(UTC) + timedelta(hours=5)
    event.ends_at = event.starts_at + timedelta(hours=2)
    db.flush()
    assert svc.send_reminders(db) == 1
    assert svc.send_reminders(db) == 0
    titles = [n["title"] for n in client.get("/users/me/notifications", headers=_h(guest)).json()["items"]]
    assert any(t.startswith("Lembrete") for t in titles)


def test_no_email_for_deleted_accounts_and_old_notifications_are_purged(db, scene):
    _, _, _, guest = scene
    svc.notify(db, guest.id, "Teste", "corpo")
    guest.status = AccountStatus.EXCLUIDA
    db.flush()
    assert svc.run_outbox(db) == 1 and mailer.outbox == []
    old = Notification(user_id=guest.id, title="velha", body="x")
    db.add(old)
    db.flush()
    old.created_at = datetime.now(UTC) - timedelta(days=120)
    db.flush()
    svc.purge_old(db)
    db.expire_all()
    assert db.get(Notification, old.id) is None
