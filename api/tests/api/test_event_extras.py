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


def test_gallery_rules_and_approval(client, db, uploads):
    owner, event = _scene(db)
    ticket = make_ticket(db, event, value=0, quantity=5)
    attendee, outsider = _u(db), _u(db)
    make_registration(db, user=attendee, ticket=ticket, used_at=datetime.now(UTC))
    make_registration(db, user=outsider, ticket=ticket)
    db.commit()

    assert client.post(f"/events/{event.id}/photos", files=_img(), headers=_h(outsider)).status_code == 403
    ok = client.post(f"/events/{event.id}/photos", files=_img(), headers=_h(attendee))
    assert ok.status_code == 201 and ok.json()["status"] == "pendente"
    pid = ok.json()["id"]
    assert client.get(f"/events/{event.id}/photos").json() == []  # ninguém vê antes de aprovar
    assert client.get(f"/events/{event.id}/photos/pending", headers=_h(attendee)).status_code == 403
    assert [p["id"] for p in client.get(f"/events/{event.id}/photos/pending", headers=_h(owner)).json()] == [pid]
    assert client.post(f"/photos/{pid}/moderate", json={"action": "approve"}, headers=_h(attendee)).status_code == 403
    assert client.post(f"/photos/{pid}/moderate", json={"action": "approve"}, headers=_h(owner)).status_code == 204
    assert len(client.get(f"/events/{event.id}/photos").json()) == 1
    assert client.delete(f"/photos/{pid}", headers=_h(outsider)).status_code == 403
    assert client.delete(f"/photos/{pid}", headers=_h(owner)).status_code == 204  # organizador modera
    assert client.delete(f"/photos/{pid}", headers=_h(owner)).status_code == 404


def test_reject_deletes_and_reports_hide_photo(client, db, uploads):
    owner, event = _scene(db)
    ticket = make_ticket(db, event, value=0, quantity=9)
    attendee = _u(db)
    make_registration(db, user=attendee, ticket=ticket, used_at=datetime.now(UTC))
    db.commit()
    first = client.post(f"/events/{event.id}/photos", files=_img(), headers=_h(attendee)).json()["id"]
    assert client.post(f"/photos/{first}/moderate", json={"action": "reject"}, headers=_h(owner)).status_code == 204
    assert client.post(f"/photos/{first}/moderate", json={"action": "reject"}, headers=_h(owner)).status_code == 404

    mine = client.post(f"/events/{event.id}/photos", files=_img(), headers=_h(owner)).json()
    assert mine["status"] == "aprovada"  # foto do organizador entra direto
    assert client.post(f"/photos/{mine['id']}/report", headers=_h(owner)).status_code == 403  # não denuncia a própria
    reporters = [_u(db) for _ in range(3)]
    for i, r in enumerate(reporters):
        assert client.post(f"/photos/{mine['id']}/report", headers=_h(r)).status_code == 204
        assert client.post(f"/photos/{mine['id']}/report", headers=_h(r)).status_code in (204, 404)  # repetir não conta em dobro
        assert len(client.get(f"/events/{event.id}/photos").json()) == (1 if i < 2 else 0)


def test_flagged_owner_photo_waits_for_review(client, db, uploads):
    owner, event = _scene(db)
    skin = make_image("PNG", (300, 200), color=(224, 172, 150))
    r = client.post(f"/events/{event.id}/photos", files={"file": ("a.png", skin, "image/png")}, headers=_h(owner))
    assert r.status_code == 201 and r.json()["status"] == "pendente" and r.json()["flagged"] is True


def test_extreme_skin_banner_is_refused(client, db, uploads):
    owner, event = _scene(db)
    skin = make_image("PNG", (300, 200), color=(224, 172, 150))
    r = client.post(f"/events/{event.id}/sponsors", data={"name": "X"}, files={"file": ("a.png", skin, "image/png")}, headers=_h(owner))
    assert r.status_code == 415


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
