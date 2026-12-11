"""Patrocinadores, resultados e galeria de fotos do evento."""
from datetime import UTC, datetime, timedelta

from app.core.security import create_access_token
from app.models import AccountStatus, PermissionType
from tests.factories import make_event, make_registration, make_ticket, make_user
from tests.imaging import make_image


def _h(user):
    return {"Authorization": f"Bearer {create_access_token(user.id)}"}


def _u(db, **kw):
    return make_user(db, status=AccountStatus.ATIVADA, **kw)


def _img():
    return {"file": ("f.png", make_image("PNG", (800, 600)), "image/png")}


def _scene(db, past=True):
    owner = _u(db, permission=PermissionType.ORGANIZADOR)
    start = datetime.now(UTC) - timedelta(hours=3) if past else datetime.now(UTC) + timedelta(days=2)
    event = make_event(db, owner=owner, starts_at=start, ends_at=start + timedelta(hours=2))
    return owner, event


def test_sponsor_crud_and_validation(client, db, uploads):
    owner, event = _scene(db)
    r = client.post(
        f"/events/{event.id}/sponsors", data={"name": "Loja X", "url": "https://x.com"}, files=_img(), headers=_h(owner)
    )
    assert r.status_code == 201, r.text
    sid = r.json()["id"]
    assert r.json()["logo"].startswith("/uploads/sponsors/")
    assert [s["name"] for s in client.get(f"/events/{event.id}/sponsors").json()] == ["Loja X"]

    bad = client.post(
        f"/events/{event.id}/sponsors", data={"name": "Mau", "url": "javascript:alert(1)"}, files=_img(), headers=_h(owner)
    )
    assert bad.status_code == 422
    stranger = _u(db, permission=PermissionType.ORGANIZADOR)
    assert client.post(f"/events/{event.id}/sponsors", data={"name": "Z"}, files=_img(), headers=_h(stranger)).status_code == 403
    assert client.delete(f"/sponsors/{sid}", headers=_h(stranger)).status_code == 403
    assert client.delete(f"/sponsors/{sid}", headers=_h(owner)).status_code == 204
    assert client.get(f"/events/{event.id}/sponsors").json() == []
    assert client.delete(f"/sponsors/{sid}", headers=_h(owner)).status_code == 404


def test_results_replace_and_order(client, db):
    owner, event = _scene(db)
    body = {"items": [{"name": "Ana", "detail": "40:12"}, {"name": "Beto"}]}
    r = client.put(f"/events/{event.id}/results", json=body, headers=_h(owner))
    assert r.status_code == 200
    assert [(x["position"], x["name"]) for x in r.json()] == [(1, "Ana"), (2, "Beto")]
    client.put(f"/events/{event.id}/results", json={"items": [{"name": "Caio"}]}, headers=_h(owner))
    assert [x["name"] for x in client.get(f"/events/{event.id}/results").json()] == ["Caio"]
    stranger = _u(db, permission=PermissionType.ORGANIZADOR)
    assert client.put(f"/events/{event.id}/results", json=body, headers=_h(stranger)).status_code == 403
    assert client.get("/events/999999/results").status_code == 404


def test_gallery_rules(client, db, uploads):
    owner, event = _scene(db)
    ticket = make_ticket(db, event, value=0, quantity=5)
    attendee, outsider = _u(db), _u(db)
    make_registration(db, user=attendee, ticket=ticket, used_at=datetime.now(UTC))
    make_registration(db, user=outsider, ticket=ticket)
    db.commit()

    assert client.post(f"/events/{event.id}/photos", files=_img(), headers=_h(outsider)).status_code == 403
    ok = client.post(f"/events/{event.id}/photos", files=_img(), headers=_h(attendee))
    assert ok.status_code == 201
    pid = ok.json()["id"]
    assert len(client.get(f"/events/{event.id}/photos").json()) == 1
    assert client.delete(f"/photos/{pid}", headers=_h(outsider)).status_code == 403
    assert client.delete(f"/photos/{pid}", headers=_h(owner)).status_code == 204  # organizador modera
    assert client.delete(f"/photos/{pid}", headers=_h(owner)).status_code == 404


def test_gallery_closed_before_event_and_open_to_organizer(client, db, uploads):
    owner, event = _scene(db, past=False)
    attendee = _u(db)
    ticket = make_ticket(db, event, value=0, quantity=5)
    make_registration(db, user=attendee, ticket=ticket, used_at=datetime.now(UTC))
    db.commit()
    assert client.post(f"/events/{event.id}/photos", files=_img(), headers=_h(attendee)).status_code == 403
    assert client.post(f"/events/{event.id}/photos", files=_img(), headers=_h(owner)).status_code == 201


def test_gallery_rejects_non_image(client, db, uploads):
    owner, event = _scene(db)
    r = client.post(
        f"/events/{event.id}/photos", files={"file": ("a.png", b"nao e imagem", "image/png")}, headers=_h(owner)
    )
    assert r.status_code == 415
