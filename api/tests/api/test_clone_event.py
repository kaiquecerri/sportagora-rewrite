"""Clonar evento: duplicar com 1 clique (mesmos dados e ingressos, data provisória)."""
from datetime import UTC, datetime, timedelta

from app.core.security import create_access_token
from app.models import AccountStatus, Event, PermissionType, Registration, Ticket
from tests.factories import make_event, make_registration, make_ticket, make_user


def _h(user):
    return {"Authorization": f"Bearer {create_access_token(user.id)}"}


def _owner(db, **kw):
    return make_user(db, status=AccountStatus.ATIVADA, permission=PermissionType.ADMINISTRADOR, **kw)


def test_clone_copies_data_and_tickets_but_not_sales_or_banner(client, db):
    owner = _owner(db)
    event = make_event(db, owner=owner, title="Pelada de sexta", banner="events/original.webp")
    ticket = make_ticket(db, event, name="Inteira", value=20, quantity=10)
    make_registration(db, ticket=ticket, paid_at=datetime.now(UTC))
    ticket.sold = 1
    db.flush()

    r = client.post(f"/events/{event.id}/clone", headers=_h(owner))
    assert r.status_code == 201
    body = r.json()
    assert body["id"] != event.id
    assert body["title"] == "Pelada de sexta"
    assert body["banner"] is None  # não copia o banner (evita os dois apontarem pro mesmo arquivo)

    starts = datetime.fromisoformat(body["starts_at"])
    assert starts > datetime.now(UTC) + timedelta(days=6)
    assert starts.hour == event.starts_at.hour  # mesma hora do original
    assert datetime.fromisoformat(body["ends_at"]) - starts == event.ends_at - event.starts_at

    copy_tickets = client.get(f"/events/{body['id']}/tickets").json()
    assert len(copy_tickets) == 1 and copy_tickets[0]["quantity"] == 10 and copy_tickets[0]["sold"] == 0
    assert db.query(Registration).count() == 1  # a inscrição original não foi copiada
    assert db.query(Event).count() == 2
    assert db.query(Ticket).count() == 2


def test_clone_rules(client, db):
    owner = make_user(db, status=AccountStatus.ATIVADA, permission=PermissionType.ORGANIZADOR)
    other = make_user(db, status=AccountStatus.ATIVADA, permission=PermissionType.ORGANIZADOR)
    event = make_event(db, owner=owner)
    assert client.post(f"/events/{event.id}/clone", headers=_h(other)).status_code == 403
    assert client.post("/events/999999/clone", headers=_h(owner)).status_code == 404
    assert client.post(f"/events/{event.id}/clone").status_code == 401


def test_clone_respects_plan_limit_and_creates_nothing(client, db):
    owner = make_user(db, status=AccountStatus.ATIVADA, permission=PermissionType.ORGANIZADOR)
    event = make_event(db, owner=owner)
    # esgota o limite do plano gratuito criando eventos até estourar
    for _ in range(10):
        r = client.post(f"/events/{event.id}/clone", headers=_h(owner))
        if r.status_code == 409:
            break
    else:
        raise AssertionError("limite do plano não foi atingido no teste")
    before = db.query(Event).count()
    assert client.post(f"/events/{event.id}/clone", headers=_h(owner)).status_code == 409
    db.expire_all()
    assert db.query(Event).count() == before
