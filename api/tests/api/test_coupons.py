"""Cupons: organizador cria, participante aplica antes de pagar, desconto vai para a cobrança."""
from datetime import UTC, datetime, timedelta
from decimal import Decimal

from app.core.security import create_access_token
from app.models import AccountStatus, Payment, PermissionType
from tests.factories import make_event, make_ticket, make_user


def _h(user):
    return {"Authorization": f"Bearer {create_access_token(user.id)}"}


def _scene(db, value=100):
    owner = make_user(db, status=AccountStatus.ATIVADA, permission=PermissionType.ORGANIZADOR)
    event = make_event(db, owner=owner)
    return owner, event, make_ticket(db, event, value=value, quantity=10)


def _reserve(client, db, ticket):
    user = make_user(db, status=AccountStatus.ATIVADA)
    reg = client.post(f"/tickets/{ticket.id}/registrations", headers=_h(user)).json()
    return user, reg["id"]


def test_organizer_manages_coupons(client, db):
    owner, event, _ = _scene(db)
    other = make_user(db, status=AccountStatus.ATIVADA, permission=PermissionType.ORGANIZADOR)
    body = {"code": " verao10 ", "percent": 10, "max_uses": 5}
    r = client.post(f"/events/{event.id}/coupons", json=body, headers=_h(owner))
    assert r.status_code == 201 and r.json()["code"] == "VERAO10" and r.json()["used"] == 0
    assert client.post(f"/events/{event.id}/coupons", json=body, headers=_h(owner)).status_code == 409
    assert client.post(f"/events/{event.id}/coupons", json={"code": "a b", "percent": 10}, headers=_h(owner)).status_code == 422
    assert client.post(f"/events/{event.id}/coupons", json={"code": "ZERO", "percent": 0}, headers=_h(owner)).status_code == 422
    assert client.post(f"/events/{event.id}/coupons", json=body, headers=_h(other)).status_code == 403
    assert client.get(f"/events/{event.id}/coupons", headers=_h(other)).status_code == 403
    assert client.get("/events/999999/coupons", headers=_h(owner)).status_code == 404
    cid = client.get(f"/events/{event.id}/coupons", headers=_h(owner)).json()[0]["id"]
    assert client.delete(f"/coupons/{cid}", headers=_h(other)).status_code == 403
    assert client.delete(f"/coupons/{cid}", headers=_h(owner)).status_code == 204
    assert client.get(f"/events/{event.id}/coupons", headers=_h(owner)).json()[0]["active"] is False
    assert client.delete("/coupons/999999", headers=_h(owner)).status_code == 404


def test_coupon_discounts_the_charge(client, db):
    owner, event, ticket = _scene(db, value=100)
    client.post(f"/events/{event.id}/coupons", json={"code": "OFF25", "percent": 25}, headers=_h(owner))
    user, reg_id = _reserve(client, db, ticket)
    q = client.put(f"/registrations/{reg_id}/coupon", json={"code": "off25"}, headers=_h(user))
    assert q.status_code == 200 and Decimal(q.json()["final"]) == Decimal("75.00")
    mine = client.get("/users/me/registrations", headers=_h(user)).json()[0]
    assert mine["coupon_code"] == "OFF25" and Decimal(mine["amount_due"]) == Decimal("75.00")
    pay = client.post(f"/registrations/{reg_id}/payment", headers=_h(user)).json()
    assert Decimal(db.get(Payment, pay["payment_id"]).amount) == Decimal("75.00")
    # remover o cupom cancela a cobrança antiga e a próxima volta ao valor cheio
    assert client.delete(f"/registrations/{reg_id}/coupon", headers=_h(user)).status_code == 204
    pay2 = client.post(f"/registrations/{reg_id}/payment", headers=_h(user)).json()
    assert pay2["payment_id"] != pay["payment_id"]
    assert Decimal(db.get(Payment, pay2["payment_id"]).amount) == Decimal("100.00")


def test_full_discount_confirms_without_payment(client, db):
    owner, event, ticket = _scene(db)
    client.post(f"/events/{event.id}/coupons", json={"code": "GRATIS", "percent": 100}, headers=_h(owner))
    user, reg_id = _reserve(client, db, ticket)
    client.put(f"/registrations/{reg_id}/coupon", json={"code": "GRATIS"}, headers=_h(user))
    r = client.post(f"/registrations/{reg_id}/payment", headers=_h(user))
    assert r.status_code == 200 and r.json() == {"payment_id": None, "checkout_url": None, "paid": True}
    mine = client.get("/users/me/registrations", headers=_h(user)).json()[0]
    assert mine["status"] == "pago" and mine["code"] and Decimal(mine["price_paid"]) == 0


def test_coupon_rules(client, db):
    owner, event, ticket = _scene(db)
    _, other_event, _ = _scene(db)
    for code, extra in (("LIMIT", {"max_uses": 1}), ("OLD", {"expires_at": (datetime.now(UTC) - timedelta(days=1)).isoformat()}), ("OFF", {})):
        client.post(f"/events/{event.id}/coupons", json={"code": code, "percent": 10, **extra}, headers=_h(owner))
    other_owner = db.get(type(owner), other_event.user_id)
    client.post(f"/events/{other_event.id}/coupons", json={"code": "FORA", "percent": 10}, headers=_h(other_owner))
    a, ra = _reserve(client, db, ticket)
    b, rb = _reserve(client, db, ticket)
    put = lambda u, r, code: client.put(f"/registrations/{r}/coupon", json={"code": code}, headers=_h(u))
    assert put(a, ra, "LIMIT").status_code == 200
    assert put(b, rb, "LIMIT").status_code == 409  # esgotado
    assert put(b, rb, "OLD").status_code == 409  # vencido
    assert put(b, rb, "FORA").status_code == 409  # cupom de outro evento
    assert put(b, rb, "NAOEXISTE").status_code == 409
    cid = next(c["id"] for c in client.get(f"/events/{event.id}/coupons", headers=_h(owner)).json() if c["code"] == "OFF")
    client.delete(f"/coupons/{cid}", headers=_h(owner))
    assert put(b, rb, "OFF").status_code == 409  # desativado
    assert put(a, 999999, "OFF").status_code == 404
    assert client.delete("/registrations/999999/coupon", headers=_h(a)).status_code == 404
    uses = next(c for c in client.get(f"/events/{event.id}/coupons", headers=_h(owner)).json() if c["code"] == "LIMIT")
    assert uses["used"] == 1


def test_coupon_invalidated_before_payment_blocks_checkout(client, db):
    owner, event, ticket = _scene(db)
    client.post(f"/events/{event.id}/coupons", json={"code": "TEMP", "percent": 50}, headers=_h(owner))
    user, reg_id = _reserve(client, db, ticket)
    client.put(f"/registrations/{reg_id}/coupon", json={"code": "TEMP"}, headers=_h(user))
    cid = client.get(f"/events/{event.id}/coupons", headers=_h(owner)).json()[0]["id"]
    client.delete(f"/coupons/{cid}", headers=_h(owner))
    r = client.post(f"/registrations/{reg_id}/payment", headers=_h(user))
    assert r.status_code == 409 and "cupom" in r.json()["detail"].lower()
    client.delete(f"/registrations/{reg_id}/coupon", headers=_h(user))
    assert client.post(f"/registrations/{reg_id}/payment", headers=_h(user)).status_code == 200


def test_free_or_paid_registration_cannot_take_coupon(client, db):
    owner, event, _ = _scene(db)
    free = make_ticket(db, event, value=0, quantity=5, name="Livre")
    client.post(f"/events/{event.id}/coupons", json={"code": "X10", "percent": 10}, headers=_h(owner))
    user, reg_id = _reserve(client, db, free)
    assert client.put(f"/registrations/{reg_id}/coupon", json={"code": "X10"}, headers=_h(user)).status_code == 409
