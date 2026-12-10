"""Preço por lote: o preço sobe conforme os lotes anteriores esgotam."""
from app.core.security import create_access_token
from app.models import AccountStatus, PermissionType
from tests.factories import make_event, make_ticket, make_user


def _h(user):
    return {"Authorization": f"Bearer {create_access_token(user.id)}"}


def _owner(db, **kw):
    return make_user(db, status=AccountStatus.ATIVADA, permission=PermissionType.ADMINISTRADOR, **kw)


def _buyer(db):
    return make_user(db, status=AccountStatus.ATIVADA)


def test_set_batches_and_current_price_advances_as_they_sell(client, db):
    owner = _owner(db)
    event = make_event(db, owner=owner)
    ticket = make_ticket(db, event, value=10, quantity=3)

    r = client.put(
        f"/tickets/{ticket.id}/batches",
        json={"batches": [{"quantity": 1, "value": "10.00"}, {"quantity": 2, "value": "20.00"}]},
        headers=_h(owner),
    )
    assert r.status_code == 200
    body = r.json()
    assert body["current_price"] == "10.00"
    assert [b["value"] for b in body["batches"]] == ["10.00", "20.00"]

    buyers = [_buyer(db) for _ in range(3)]
    reg_ids = []
    for i, buyer in enumerate(buyers):
        reg = client.post(f"/tickets/{ticket.id}/registrations", headers=_h(buyer)).json()
        reg_ids.append(reg["id"])
        expected = "10.00" if i == 0 else "20.00"
        assert reg["amount_due"] == expected
        # confere também o preço ATUAL do ingresso, já olhando pra próxima venda
        current = client.get(f"/events/{event.id}/tickets").json()[0]["current_price"]
        assert current == "20.00"  # esgotou o 1º lote logo na 1ª venda


def test_batch_price_is_locked_in_even_if_later_batches_sell_out(client, db):
    owner = _owner(db)
    event = make_event(db, owner=owner)
    ticket = make_ticket(db, event, value=10, quantity=2)
    client.put(
        f"/tickets/{ticket.id}/batches",
        json={"batches": [{"quantity": 1, "value": "10.00"}, {"quantity": 1, "value": "20.00"}]},
        headers=_h(owner),
    )
    first = _buyer(db)
    reg = client.post(f"/tickets/{ticket.id}/registrations", headers=_h(first)).json()
    assert reg["amount_due"] == "10.00"  # travou no preço do 1º lote

    second = _buyer(db)
    client.post(f"/tickets/{ticket.id}/registrations", headers=_h(second))  # esgota o 2º lote

    pid = client.post(f"/registrations/{reg['id']}/payment", headers=_h(first)).json()["payment_id"]
    client.post(f"/payments/{pid}/simulate", headers=_h(first))
    mine = client.get("/users/me/registrations", headers=_h(first)).json()[0]
    assert mine["price_paid"] == "10.00"  # pagou o preço travado, não o do lote seguinte


def test_cannot_set_batches_after_a_sale_or_with_wrong_total(client, db):
    owner = _owner(db)
    event = make_event(db, owner=owner)
    ticket = make_ticket(db, event, value=10, quantity=5)

    r = client.put(
        f"/tickets/{ticket.id}/batches", json={"batches": [{"quantity": 2, "value": "10.00"}]}, headers=_h(owner)
    )
    assert r.status_code == 409 and "quantidade" in r.json()["detail"]

    buyer = _buyer(db)
    client.post(f"/tickets/{ticket.id}/registrations", headers=_h(buyer))
    r = client.put(
        f"/tickets/{ticket.id}/batches", json={"batches": [{"quantity": 5, "value": "10.00"}]}, headers=_h(owner)
    )
    assert r.status_code == 409 and "venda" in r.json()["detail"]


def test_clearing_batches_goes_back_to_flat_pricing(client, db):
    owner = _owner(db)
    event = make_event(db, owner=owner)
    ticket = make_ticket(db, event, value=10, quantity=2)
    client.put(
        f"/tickets/{ticket.id}/batches",
        json={"batches": [{"quantity": 1, "value": "10.00"}, {"quantity": 1, "value": "20.00"}]},
        headers=_h(owner),
    )
    r = client.put(f"/tickets/{ticket.id}/batches", json={"batches": []}, headers=_h(owner))
    assert r.status_code == 200
    body = r.json()
    assert body["batches"] == [] and body["current_price"] == body["value"]


def test_set_batches_requires_ownership_or_existing_ticket(client, db):
    owner = _owner(db)
    other = make_user(db, status=AccountStatus.ATIVADA, permission=PermissionType.ORGANIZADOR)
    event = make_event(db, owner=owner)
    ticket = make_ticket(db, event, value=10, quantity=5)
    r = client.put(
        f"/tickets/{ticket.id}/batches", json={"batches": [{"quantity": 5, "value": "10.00"}]}, headers=_h(other)
    )
    assert r.status_code == 403
    r = client.put("/tickets/999999/batches", json={"batches": []}, headers=_h(owner))
    assert r.status_code == 404
