"""Sugestão de esporte pelos usuários e decisão do administrador."""
from app.core.security import create_access_token
from app.models import AccountStatus, Notification, PermissionType, Sport
from tests.factories import make_user


def _h(user):
    return {"Authorization": f"Bearer {create_access_token(user.id)}"}


def _u(db, **kw):
    return make_user(db, status=AccountStatus.ATIVADA, **kw)


def test_suggest_then_admin_approves_creates_sport(client, db):
    user, admin = _u(db), _u(db, permission=PermissionType.ADMINISTRADOR)
    assert client.post("/sports/suggestions", json={"name": "Padel"}).status_code == 401
    assert client.post("/sports/suggestions", json={"name": "Padel"}, headers=_h(user)).status_code == 201
    page = client.get("/admin/sport-suggestions", headers=_h(admin)).json()
    assert page["total"] == 1 and page["items"][0]["name"] == "Padel"
    sid = page["items"][0]["id"]
    assert client.get("/admin/sport-suggestions", headers=_h(user)).status_code == 403
    assert client.post(f"/admin/sport-suggestions/{sid}", json={"action": "approve"}, headers=_h(admin)).status_code == 204
    assert db.query(Sport).filter(Sport.name == "Padel").count() == 1
    assert db.query(Notification).filter(Notification.user_id == user.id, Notification.title == "Esporte aprovado").count() == 1
    assert client.post(f"/admin/sport-suggestions/{sid}", json={"action": "reject"}, headers=_h(admin)).status_code == 404


def test_reject_and_validation(client, db):
    user, admin = _u(db), _u(db, permission=PermissionType.ADMINISTRADOR)
    assert client.post("/sports/suggestions", json={"name": "x"}, headers=_h(user)).status_code == 422
    existing = db.query(Sport).first()
    r = client.post("/sports/suggestions", json={"name": existing.name.upper()}, headers=_h(user))
    assert r.status_code == 409  # já existe (sem diferenciar maiúsculas)
    client.post("/sports/suggestions", json={"name": "Squash"}, headers=_h(user))
    sid = client.get("/admin/sport-suggestions", headers=_h(admin)).json()["items"][0]["id"]
    assert client.post(f"/admin/sport-suggestions/{sid}", json={"action": "reject"}, headers=_h(admin)).status_code == 204
    assert client.get("/admin/sport-suggestions", headers=_h(admin)).json()["total"] == 0
    assert db.query(Sport).filter(Sport.name == "Squash").count() == 0


def test_pending_limit_per_user(client, db):
    user = _u(db)
    codes = [client.post("/sports/suggestions", json={"name": f"Esporte {i}"}, headers=_h(user)).status_code for i in range(7)]
    assert codes == [201] * 5 + [409] * 2
