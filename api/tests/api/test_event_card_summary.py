"""A listagem traz o menor preço e as vagas restantes (cartões da home)."""
from decimal import Decimal

from app.core.security import create_access_token
from app.models import AccountStatus, PermissionType
from tests.factories import make_event, make_ticket, make_user


def test_list_has_min_price_and_spots(client, db):
    owner = make_user(db, status=AccountStatus.ATIVADA, permission=PermissionType.ORGANIZADOR)
    event = make_event(db, owner=owner, title="Com ingressos")
    empty = make_event(db, owner=owner, title="Sem ingressos")
    make_ticket(db, event=event, value=Decimal(30), quantity=10, sold=4)
    make_ticket(db, event=event, value=Decimal(15), quantity=5, sold=0)

    items = {e["title"]: e for e in client.get("/events?q=ingressos").json()["items"]}
    assert Decimal(items["Com ingressos"]["min_price"]) == Decimal(15)
    assert items["Com ingressos"]["spots_left"] == 11
    assert items["Sem ingressos"]["min_price"] is None and items["Sem ingressos"]["spots_left"] is None

    headers = {"Authorization": f"Bearer {create_access_token(owner.id)}"}
    mine = {e["title"]: e for e in client.get("/users/me/events", headers=headers).json()}
    assert mine["Com ingressos"]["spots_left"] == 11
    assert empty.id
    me = make_user(db, status=AccountStatus.ATIVADA)
    mh = {"Authorization": f"Bearer {create_access_token(me.id)}"}
    client.put(f"/events/{event.id}/favorite", headers=mh)
    fav = client.get("/users/me/favorites", headers=mh).json()
    assert fav[0]["min_price"] is not None
