"""Transferência de ingresso pago para outra pessoa."""
from datetime import UTC, datetime, timedelta

from app.core.security import create_access_token
from app.models import AccountStatus, Registration
from tests.factories import make_event, make_ticket, make_user


def _h(user):
    return {"Authorization": f"Bearer {create_access_token(user.id)}"}


def _user(db, **kw):
    return make_user(db, status=AccountStatus.ATIVADA, **kw)


def _paid_registration(client, db, owner):
    event = make_event(db, owner=owner)
    ticket = make_ticket(db, event, value=50, quantity=5)
    holder = _user(db)
    reg = client.post(f"/tickets/{ticket.id}/registrations", headers=_h(holder)).json()
    pid = client.post(f"/registrations/{reg['id']}/payment", headers=_h(holder)).json()["payment_id"]
    client.post(f"/payments/{pid}/simulate", headers=_h(holder))
    return event, ticket, holder, reg["id"]


def test_transfer_moves_the_registration_to_the_recipient(client, db):
    owner = _user(db)
    _event, _ticket, holder, reg_id = _paid_registration(client, db, owner)
    recipient = _user(db)

    r = client.post(f"/registrations/{reg_id}/transfer", json={"to_email": recipient.email}, headers=_h(holder))
    assert r.status_code == 200
    body = r.json()
    assert body["status"] == "pago" and body["code"]  # continua pago, mesmo QR code

    assert client.get("/users/me/registrations", headers=_h(holder)).json() == []
    mine = client.get("/users/me/registrations", headers=_h(recipient)).json()
    assert len(mine) == 1 and mine[0]["id"] == reg_id and mine[0]["code"] == body["code"]


def test_cannot_transfer_an_unpaid_or_free_registration(client, db):
    owner = _user(db)
    event = make_event(db, owner=owner)
    free_ticket = make_ticket(db, event, value=0, quantity=5)
    paid_ticket = make_ticket(db, event, value=50, quantity=5)
    holder, holder2, recipient = _user(db), _user(db), _user(db)

    free_reg = client.post(f"/tickets/{free_ticket.id}/registrations", headers=_h(holder)).json()
    assert client.post(f"/registrations/{free_reg['id']}/transfer", json={"to_email": recipient.email}, headers=_h(holder)).status_code == 409

    pending_reg = client.post(f"/tickets/{paid_ticket.id}/registrations", headers=_h(holder2)).json()
    r = client.post(f"/registrations/{pending_reg['id']}/transfer", json={"to_email": recipient.email}, headers=_h(holder2))
    assert r.status_code == 409 and "pago" in r.json()["detail"]


def test_cannot_transfer_to_someone_without_an_account_or_already_registered(client, db):
    owner = _user(db)
    _event, ticket, holder, reg_id = _paid_registration(client, db, owner)
    r = client.post(f"/registrations/{reg_id}/transfer", json={"to_email": "ninguem@sportagora.demo"}, headers=_h(holder))
    assert r.status_code == 409 and "conta" in r.json()["detail"]

    already = _user(db)
    client.post(f"/tickets/{ticket.id}/registrations", headers=_h(already))
    r = client.post(f"/registrations/{reg_id}/transfer", json={"to_email": already.email}, headers=_h(holder))
    assert r.status_code == 409 and "inscrito" in r.json()["detail"]


def test_cannot_transfer_a_used_ticket_or_after_the_event_started(client, db):
    owner = _user(db)
    event, _ticket, holder, reg_id = _paid_registration(client, db, owner)
    recipient = _user(db)

    db.query(Registration).filter(Registration.id == reg_id).one().used_at = datetime.now(UTC)
    db.flush()
    r = client.post(f"/registrations/{reg_id}/transfer", json={"to_email": recipient.email}, headers=_h(holder))
    assert r.status_code == 409 and "utilizado" in r.json()["detail"]

    event.starts_at = datetime.now(UTC) - timedelta(hours=1)
    db.query(Registration).filter(Registration.id == reg_id).one().used_at = None
    db.flush()
    r = client.post(f"/registrations/{reg_id}/transfer", json={"to_email": recipient.email}, headers=_h(holder))
    assert r.status_code == 409 and "começou" in r.json()["detail"]


def test_transfer_requires_ownership(client, db):
    owner = _user(db)
    _, _, holder, reg_id = _paid_registration(client, db, owner)
    stranger = _user(db)
    r = client.post(f"/registrations/{reg_id}/transfer", json={"to_email": holder.email}, headers=_h(stranger))
    assert r.status_code == 404
