"""Avaliações e fotos de locais do Pratique."""
from app.core.security import create_access_token
from app.models import AccountStatus, PermissionType, Place
from tests.factories import make_user
from tests.imaging import make_image


def _h(user):
    return {"Authorization": f"Bearer {create_access_token(user.id)}"}


def _u(db, **kw):
    return make_user(db, status=AccountStatus.ATIVADA, **kw)


def _place(db, status="aprovado"):
    p = Place(name="Quadra", address="Rua A", city="Barueri", uf="SP", lat=-23.5, lng=-46.8, status=status)
    db.add(p)
    db.commit()
    return p


def _img():
    return {"file": ("f.png", make_image("PNG", (800, 600)), "image/png")}


def test_review_upsert_and_summary(client, db):
    place, a, b = _place(db), _u(db), _u(db)
    assert client.put(f"/places/{place.id}/reviews", json={"rating": 5, "comment": "ótima"}, headers=_h(a)).status_code == 204
    client.put(f"/places/{place.id}/reviews", json={"rating": 3}, headers=_h(b))
    client.put(f"/places/{place.id}/reviews", json={"rating": 1}, headers=_h(a))  # atualiza
    s = client.get(f"/places/{place.id}/reviews").json()
    assert s["count"] == 2 and s["average"] == 2.0
    assert client.put(f"/places/{place.id}/reviews", json={"rating": 9}, headers=_h(a)).status_code == 422
    assert client.put(f"/places/{place.id}/reviews", json={"rating": 4}).status_code == 401


def test_pending_or_missing_place_is_404(client, db):
    pending = _place(db, "pendente")
    u = _u(db)
    assert client.get(f"/places/{pending.id}/reviews").status_code == 404
    assert client.put("/places/99999/reviews", json={"rating": 4}, headers=_h(u)).status_code == 404
    assert client.get(f"/places/{pending.id}/photos").status_code == 404
    assert client.post(f"/places/{pending.id}/photos", files=_img(), headers=_h(u)).status_code == 404


def test_photo_flow_and_permissions(client, db, uploads):
    place, a, b = _place(db), _u(db), _u(db)
    admin = _u(db, permission=PermissionType.ADMINISTRADOR)
    r = client.post(f"/places/{place.id}/photos", files=_img(), headers=_h(a))
    assert r.status_code == 201
    pid = r.json()["id"]
    assert len(client.get(f"/places/{place.id}/photos").json()) == 1
    assert client.delete(f"/place-photos/{pid}", headers=_h(b)).status_code == 403
    assert client.delete(f"/place-photos/{pid}", headers=_h(admin)).status_code == 204
    assert client.delete(f"/place-photos/{pid}", headers=_h(a)).status_code == 404


def test_photo_limit_and_invalid(client, db, uploads):
    place, a = _place(db), _u(db)
    bad = client.post(f"/places/{place.id}/photos", files={"file": ("a.png", b"x", "image/png")}, headers=_h(a))
    assert bad.status_code == 415
    for _ in range(5):
        assert client.post(f"/places/{place.id}/photos", files=_img(), headers=_h(a)).status_code == 201
    assert client.post(f"/places/{place.id}/photos", files=_img(), headers=_h(a)).status_code == 403


def test_flagged_place_photo_waits_for_admin_and_reports_hide(client, db, uploads):
    place, a = _place(db), _u(db)
    admin = _u(db, permission=PermissionType.ADMINISTRADOR)
    skin = make_image("PNG", (300, 200), color=(224, 172, 150))
    r = client.post(f"/places/{place.id}/photos", files={"file": ("a.png", skin, "image/png")}, headers=_h(a))
    assert r.status_code == 201 and r.json()["status"] == "pendente"
    pid = r.json()["id"]
    assert client.get(f"/places/{place.id}/photos").json() == []
    q = client.get("/admin/place-photos", headers=_h(admin)).json()
    assert q["total"] == 1 and q["items"][0]["id"] == pid
    assert client.get("/admin/place-photos", headers=_h(a)).status_code == 403
    assert client.post(f"/admin/place-photos/{pid}", json={"action": "approve"}, headers=_h(admin)).status_code == 204
    assert len(client.get(f"/places/{place.id}/photos").json()) == 1
    assert client.post(f"/place-photos/{pid}/report", headers=_h(a)).status_code == 403  # a própria
    for _ in range(3):
        assert client.post(f"/place-photos/{pid}/report", headers=_h(_u(db))).status_code == 204
    assert client.get(f"/places/{place.id}/photos").json() == []
    assert client.post(f"/place-photos/{pid}/report", headers=_h(_u(db))).status_code == 404  # já oculta
    assert client.post(f"/admin/place-photos/{pid}", json={"action": "reject"}, headers=_h(admin)).status_code == 204
    assert client.post(f"/admin/place-photos/{pid}", json={"action": "reject"}, headers=_h(admin)).status_code == 404
