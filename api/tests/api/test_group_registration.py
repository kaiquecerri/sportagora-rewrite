"""Compra em grupo: reservar várias vagas de uma vez, uma para cada e-mail."""
from app.core.security import create_access_token
from app.models import AccountStatus
from tests.factories import make_event, make_ticket, make_user


def _h(user):
    return {"Authorization": f"Bearer {create_access_token(user.id)}"}


def _user(db, **kw):
    return make_user(db, status=AccountStatus.ATIVADA, **kw)


def test_group_registration_free_ticket(client, db):
    owner = _user(db)
    event = make_event(db, owner=owner)
    ticket = make_ticket(db, event, value=0, quantity=5)
    buyer, a, b = _user(db), _user(db), _user(db)

    r = client.post(
        f"/tickets/{ticket.id}/registrations/group", json={"emails": [a.email, b.email]}, headers=_h(buyer)
    )
    assert r.status_code == 201
    items = r.json()
    assert len(items) == 2
    assert all(i["ok"] and i["registration_id"] for i in items)

    assert client.get("/users/me/registrations", headers=_h(a)).json()[0]["status"] == "pago"
    assert client.get("/users/me/registrations", headers=_h(b)).json()[0]["status"] == "pago"
    db.refresh(ticket)
    assert ticket.sold == 2


def test_group_registration_paid_ticket_each_pays_their_own(client, db):
    owner = _user(db)
    event = make_event(db, owner=owner)
    ticket = make_ticket(db, event, value=50, quantity=5)
    buyer, a = _user(db), _user(db)

    r = client.post(f"/tickets/{ticket.id}/registrations/group", json={"emails": [a.email]}, headers=_h(buyer))
    assert r.status_code == 201 and r.json()[0]["ok"]

    mine = client.get("/users/me/registrations", headers=_h(a)).json()[0]
    assert mine["status"] == "pendente" and mine["needs_payment"] and mine["pay_until"]
    # a compra em grupo só reserva; quem paga é cada um por si (fluxo de pagamento já existente)
    assert client.post(f"/registrations/{mine['id']}/payment", headers=_h(buyer)).status_code == 404


def test_group_registration_reports_partial_failures(client, db):
    owner = _user(db)
    event = make_event(db, owner=owner)
    ticket = make_ticket(db, event, value=0, quantity=1)
    buyer, already, nobody = _user(db), _user(db), "ninguem@sportagora.demo"
    client.post(f"/tickets/{ticket.id}/registrations", headers=_h(already))

    r = client.post(
        f"/tickets/{ticket.id}/registrations/group", json={"emails": [nobody, already.email]}, headers=_h(buyer)
    )
    assert r.status_code == 201
    items = {i["email"]: i for i in r.json()}
    assert items[nobody]["ok"] is False and "conta" in items[nobody]["reason"]
    assert items[already.email]["ok"] is False and "inscrito" in items[already.email]["reason"]


def test_group_registration_stops_when_sold_out(client, db):
    owner = _user(db)
    event = make_event(db, owner=owner)
    ticket = make_ticket(db, event, value=0, quantity=1)
    buyer, a, b = _user(db), _user(db), _user(db)

    r = client.post(
        f"/tickets/{ticket.id}/registrations/group", json={"emails": [a.email, b.email]}, headers=_h(buyer)
    )
    items = {i["email"]: i for i in r.json()}
    assert items[a.email]["ok"] is True
    assert items[b.email]["ok"] is False and "esgot" in items[b.email]["reason"]


def test_group_registration_ticket_not_found(client, db):
    buyer = _user(db)
    r = client.post("/tickets/999999/registrations/group", json={"emails": [buyer.email]}, headers=_h(buyer))
    assert r.status_code == 404


def test_group_registration_rejects_empty_list(client, db):
    buyer = _user(db)
    owner = _user(db)
    event = make_event(db, owner=owner)
    ticket = make_ticket(db, event, value=0, quantity=5)
    r = client.post(f"/tickets/{ticket.id}/registrations/group", json={"emails": []}, headers=_h(buyer))
    assert r.status_code == 422
