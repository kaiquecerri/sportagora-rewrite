"""Lista de espera: entrar na fila, promoção automática quando abre vaga, vagas pagas e limpeza."""
import contextlib
from datetime import UTC, datetime, timedelta

import pytest

from app.core.config import settings
from app.core.security import create_access_token
from app.models import (
    AccountStatus,
    Notification,
    PermissionType,
    Registration,
    WaitlistEntry,
)
from app.services import notifications, payments
from tests.factories import make_event, make_ticket, make_user


def _h(user):
    return {"Authorization": f"Bearer {create_access_token(user.id)}"}


def _user(db, **kw):
    return make_user(db, status=AccountStatus.ATIVADA, **kw)


@pytest.fixture
def owner(db):
    return _user(db, permission=PermissionType.ORGANIZADOR)


def _full_free_ticket(client, db, owner, quantity=1):
    event = make_event(db, owner=owner)
    ticket = make_ticket(db, event, value=0, quantity=quantity)
    holder = _user(db)
    assert client.post(f"/tickets/{ticket.id}/registrations", headers=_h(holder)).status_code == 201
    return event, ticket, holder


def test_cannot_join_while_there_are_spots(client, db, owner):
    event = make_event(db, owner=owner)
    ticket = make_ticket(db, event, value=0, quantity=5)
    r = client.post(f"/tickets/{ticket.id}/waitlist", headers=_h(_user(db)))
    assert r.status_code == 409 and "vagas" in r.json()["detail"]


def test_join_position_duplicates_and_leave(client, db, owner):
    _, ticket, holder = _full_free_ticket(client, db, owner)
    a, b = _user(db), _user(db)
    assert client.post(f"/tickets/{ticket.id}/waitlist", headers=_h(a)).json()["position"] == 1
    assert client.post(f"/tickets/{ticket.id}/waitlist", headers=_h(b)).json()["position"] == 2
    assert client.post(f"/tickets/{ticket.id}/waitlist", headers=_h(a)).status_code == 409  # já está na fila
    assert client.post(f"/tickets/{ticket.id}/waitlist", headers=_h(holder)).status_code == 409  # já inscrito
    assert client.post("/tickets/999999/waitlist", headers=_h(a)).status_code == 404
    mine = client.get("/users/me/waitlist", headers=_h(b)).json()
    assert len(mine) == 1 and mine[0]["position"] == 2 and mine[0]["ticket_id"] == ticket.id
    assert client.delete(f"/tickets/{ticket.id}/waitlist", headers=_h(a)).status_code == 204
    assert client.delete(f"/tickets/{ticket.id}/waitlist", headers=_h(a)).status_code == 404
    assert client.get("/users/me/waitlist", headers=_h(b)).json()[0]["position"] == 1  # a fila andou


def test_first_in_line_gets_the_spot_when_someone_cancels(client, db, owner):
    _, ticket, holder = _full_free_ticket(client, db, owner)
    a, b = _user(db), _user(db)
    client.post(f"/tickets/{ticket.id}/waitlist", headers=_h(a))
    client.post(f"/tickets/{ticket.id}/waitlist", headers=_h(b))
    reg_id = client.get("/users/me/registrations", headers=_h(holder)).json()[0]["id"]
    assert client.delete(f"/registrations/{reg_id}", headers=_h(holder)).status_code == 204

    offer = client.get("/users/me/waitlist", headers=_h(a)).json()[0]
    assert offer["offered"] and offer["claim_deadline"]  # vaga oferecida, aguardando confirmação
    assert client.get("/users/me/registrations", headers=_h(a)).json() == []  # ainda não confirmou
    assert client.get("/users/me/registrations", headers=_h(b)).json() == []
    assert client.get("/users/me/waitlist", headers=_h(b)).json()[0]["position"] == 2  # a vaga de "a" não conta mais

    assert client.post(f"/tickets/{ticket.id}/waitlist/claim", headers=_h(a)).status_code == 201
    mine = client.get("/users/me/registrations", headers=_h(a)).json()
    assert len(mine) == 1 and mine[0]["status"] == "pago" and mine[0]["code"]  # grátis: já inscrito
    assert client.get("/users/me/waitlist", headers=_h(a)).json() == []
    assert client.get("/users/me/waitlist", headers=_h(b)).json()[0]["position"] == 1
    titles = [n.title for n in db.query(Notification).filter(Notification.user_id == a.id)]
    assert "Vaga liberada: confirme sua presença" in titles
    db.refresh(ticket)
    assert ticket.sold == 1  # a vaga foi ocupada de novo, sem sobrar nem faltar


def test_paid_ticket_spot_goes_to_the_queue_with_a_payment_hold(client, db, owner):
    event = make_event(db, owner=owner)
    ticket = make_ticket(db, event, value=30, quantity=1)
    holder, waiting = _user(db), _user(db)
    assert client.post(f"/tickets/{ticket.id}/registrations", headers=_h(holder)).status_code == 201
    client.post(f"/tickets/{ticket.id}/waitlist", headers=_h(waiting))

    # a reserva de quem não pagou vence: a vaga passa direto para a fila
    row = db.query(Registration).filter(Registration.user_id == holder.id).one()
    row.created_at = datetime.now(UTC) - timedelta(minutes=settings.payment_hold_minutes + 1)
    db.flush()
    assert payments.release_expired(db) == 1

    mine = client.get("/users/me/registrations", headers=_h(waiting)).json()
    assert len(mine) == 1 and mine[0]["status"] == "pendente" and mine[0]["needs_payment"] and mine[0]["pay_until"]
    assert client.get("/users/me/registrations", headers=_h(holder)).json() == []


def test_worker_tick_releases_expired_and_promotes(client, db, owner):
    event = make_event(db, owner=owner)
    ticket = make_ticket(db, event, value=30, quantity=1)
    holder, waiting = _user(db), _user(db)
    client.post(f"/tickets/{ticket.id}/registrations", headers=_h(holder))
    client.post(f"/tickets/{ticket.id}/waitlist", headers=_h(waiting))
    db.query(Registration).filter(Registration.user_id == holder.id).one().created_at = datetime.now(UTC) - timedelta(hours=2)
    db.flush()
    notifications.tick(lambda: contextlib.nullcontext(db))
    assert len(client.get("/users/me/registrations", headers=_h(waiting)).json()) == 1


def test_refund_of_a_paid_ticket_promotes_the_next(client, db, owner):
    event = make_event(db, owner=owner)
    ticket = make_ticket(db, event, value=30, quantity=1)
    holder, waiting = _user(db), _user(db)
    reg = client.post(f"/tickets/{ticket.id}/registrations", headers=_h(holder)).json()
    pid = client.post(f"/registrations/{reg['id']}/payment", headers=_h(holder)).json()["payment_id"]
    client.post(f"/payments/{pid}/simulate", headers=_h(holder))
    client.post(f"/tickets/{ticket.id}/waitlist", headers=_h(waiting))
    assert client.delete(f"/registrations/{reg['id']}", headers=_h(holder)).status_code == 204
    assert client.get("/users/me/registrations", headers=_h(waiting)).json()[0]["status"] == "pendente"


def test_raising_the_quantity_promotes_the_queue(client, db, owner):
    _, ticket, _ = _full_free_ticket(client, db, owner)
    a, b = _user(db), _user(db)
    client.post(f"/tickets/{ticket.id}/waitlist", headers=_h(a))
    client.post(f"/tickets/{ticket.id}/waitlist", headers=_h(b))
    assert client.patch(f"/tickets/{ticket.id}", json={"quantity": 2}, headers=_h(owner)).status_code == 200
    assert client.get("/users/me/waitlist", headers=_h(a)).json()[0]["offered"]
    assert client.post(f"/tickets/{ticket.id}/waitlist/claim", headers=_h(a)).status_code == 201
    assert len(client.get("/users/me/registrations", headers=_h(a)).json()) == 1
    assert client.get("/users/me/registrations", headers=_h(b)).json() == []  # só havia 1 vaga nova


def test_promotion_skips_unavailable_people_and_clears_other_queues(client, db, owner):
    event, ticket, holder = _full_free_ticket(client, db, owner)
    other = make_ticket(db, event, value=0, quantity=1, name="Meia")
    filler = _user(db)
    client.post(f"/tickets/{other.id}/registrations", headers=_h(filler))
    gone, good = _user(db), _user(db)
    for u in (gone, good):
        client.post(f"/tickets/{ticket.id}/waitlist", headers=_h(u))
    client.post(f"/tickets/{other.id}/waitlist", headers=_h(good))  # também na fila do outro ingresso
    gone.status = AccountStatus.DESATIVADA  # conta desativada: é pulada
    db.flush()
    reg_id = client.get("/users/me/registrations", headers=_h(holder)).json()[0]["id"]
    client.delete(f"/registrations/{reg_id}", headers=_h(holder))
    assert client.get("/users/me/waitlist", headers=_h(good)).json()[0]["offered"]
    assert db.query(WaitlistEntry).filter(WaitlistEntry.user_id == good.id).count() == 1  # já saiu da outra fila
    assert client.post(f"/tickets/{ticket.id}/waitlist/claim", headers=_h(good)).status_code == 201
    assert len(client.get("/users/me/registrations", headers=_h(good)).json()) == 1
    assert db.query(WaitlistEntry).filter(WaitlistEntry.user_id == good.id).count() == 0  # saiu da outra fila
    assert db.query(WaitlistEntry).filter(WaitlistEntry.user_id == gone.id).count() == 0


def test_finished_or_deactivated_event_clears_the_queue(client, db, owner):
    from app.services import waitlist

    _, ticket, _ = _full_free_ticket(client, db, owner)
    waiting = _user(db)
    client.post(f"/tickets/{ticket.id}/waitlist", headers=_h(waiting))
    event = db.get(type(make_event(db)), ticket.event_id)
    event.ends_at = datetime.now(UTC) - timedelta(hours=1)
    event.starts_at = event.ends_at - timedelta(hours=2)
    db.flush()
    assert waitlist.promote(db, ticket) == 0
    assert db.query(WaitlistEntry).filter(WaitlistEntry.ticket_id == ticket.id).count() == 0
    assert client.post(f"/tickets/{ticket.id}/waitlist", headers=_h(_user(db))).status_code == 409  # evento terminou


def test_claim_requires_an_active_offer(client, db, owner):
    _, ticket, _holder = _full_free_ticket(client, db, owner)
    a = _user(db)
    client.post(f"/tickets/{ticket.id}/waitlist", headers=_h(a))
    r = client.post(f"/tickets/{ticket.id}/waitlist/claim", headers=_h(a))
    assert r.status_code == 404  # ainda não foi oferecida: ninguém cancelou


def test_unclaimed_offer_expires_and_passes_to_the_next(client, db, owner):
    from app.models import WaitlistEntry
    from app.services import waitlist

    _, ticket, holder = _full_free_ticket(client, db, owner)
    a, b = _user(db), _user(db)
    client.post(f"/tickets/{ticket.id}/waitlist", headers=_h(a))
    client.post(f"/tickets/{ticket.id}/waitlist", headers=_h(b))
    reg_id = client.get("/users/me/registrations", headers=_h(holder)).json()[0]["id"]
    client.delete(f"/registrations/{reg_id}", headers=_h(holder))

    entry = db.query(WaitlistEntry).filter(WaitlistEntry.user_id == a.id).one()
    entry.claim_deadline = datetime.now(UTC) - timedelta(minutes=1)
    db.flush()
    assert waitlist.release_expired_offers(db, ticket.id) == 1

    assert client.post(f"/tickets/{ticket.id}/waitlist/claim", headers=_h(a)).status_code == 404
    assert client.get("/users/me/waitlist", headers=_h(a)).json() == []  # saiu da fila, perdeu a vez
    offer = client.get("/users/me/waitlist", headers=_h(b)).json()[0]
    assert offer["offered"]  # repassada para o próximo
    assert client.post(f"/tickets/{ticket.id}/waitlist/claim", headers=_h(b)).status_code == 201
    db.refresh(ticket)
    assert ticket.sold == 1  # nunca sobrou vaga reservada em dobro


def test_leaving_an_offered_spot_passes_it_to_the_next(client, db, owner):
    _, ticket, holder = _full_free_ticket(client, db, owner)
    a, b = _user(db), _user(db)
    client.post(f"/tickets/{ticket.id}/waitlist", headers=_h(a))
    client.post(f"/tickets/{ticket.id}/waitlist", headers=_h(b))
    reg_id = client.get("/users/me/registrations", headers=_h(holder)).json()[0]["id"]
    client.delete(f"/registrations/{reg_id}", headers=_h(holder))
    assert client.get("/users/me/waitlist", headers=_h(a)).json()[0]["offered"]

    assert client.delete(f"/tickets/{ticket.id}/waitlist", headers=_h(a)).status_code == 204
    assert client.get("/users/me/waitlist", headers=_h(b)).json()[0]["offered"]  # passou direto para b
    assert client.post(f"/tickets/{ticket.id}/waitlist/claim", headers=_h(b)).status_code == 201
    db.refresh(ticket)
    assert ticket.sold == 1


def test_deleting_my_account_frees_my_spot_for_the_queue(client, db, owner):
    from app.core.security import hash_password

    event = make_event(db, owner=owner)
    ticket = make_ticket(db, event, value=0, quantity=1)
    leaver = _user(db, password_hash=hash_password("Senha-Forte-123!"))
    client.post(f"/tickets/{ticket.id}/registrations", headers=_h(leaver))
    waiting = _user(db)
    client.post(f"/tickets/{ticket.id}/waitlist", headers=_h(waiting))
    r = client.post("/users/me/delete", json={"password": "Senha-Forte-123!"}, headers=_h(leaver))
    assert r.status_code == 204
    assert client.get("/users/me/waitlist", headers=_h(waiting)).json()[0]["offered"]
    assert client.post(f"/tickets/{ticket.id}/waitlist/claim", headers=_h(waiting)).status_code == 201
    assert len(client.get("/users/me/registrations", headers=_h(waiting)).json()) == 1
