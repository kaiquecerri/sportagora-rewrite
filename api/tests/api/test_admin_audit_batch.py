"""Log de auditoria e ações em lote do admin."""
from app.core.security import create_access_token
from app.models import AccountStatus, EventReport, PermissionType
from tests.factories import make_event, make_user


def _h(user):
    return {"Authorization": f"Bearer {create_access_token(user.id)}"}


def _admin(db):
    return make_user(db, permission=PermissionType.ADMINISTRADOR, status=AccountStatus.ATIVADA)


def test_admin_actions_are_logged(client, db):
    admin = _admin(db)
    target = make_user(db, status=AccountStatus.ATIVADA)
    r = client.patch(f"/admin/users/{target.id}", json={"name": "Novo Nome"}, headers=_h(admin))
    assert r.status_code == 200
    page = client.get("/admin/audit", headers=_h(admin)).json()
    assert page["total"] >= 1
    first = page["items"][0]
    assert first["action"] == "user.update" and first["target_id"] == target.id
    assert "name" in first["detail"] and first["actor_name"] == admin.name


def test_audit_requires_admin(client, db):
    user = make_user(db, status=AccountStatus.ATIVADA)
    assert client.get("/admin/audit", headers=_h(user)).status_code == 403
    assert client.get("/admin/audit").status_code == 401


def test_batch_dismiss_reports(client, db):
    admin = _admin(db)
    owner = make_user(db, status=AccountStatus.ATIVADA, permission=PermissionType.ORGANIZADOR)
    ids = []
    for _ in range(2):
        event = make_event(db, owner=owner)
        reporter = make_user(db, status=AccountStatus.ATIVADA)
        rep = EventReport(event_id=event.id, reporter_id=reporter.id, reason="spam")
        db.add(rep)
        db.flush()
        ids.append(rep.id)
    db.commit()
    r = client.post("/admin/reports-batch", json={"ids": [*ids, 999999], "action": "dismiss"}, headers=_h(admin))
    assert r.status_code == 200
    assert r.json() == {"done": 2, "failed": [999999]}
    db.expire_all()
    assert all(db.get(EventReport, i).status == "descartada" for i in ids)
    actions = [i["action"] for i in client.get("/admin/audit", headers=_h(admin)).json()["items"]]
    assert actions.count("report.dismiss") == 2


def test_batch_users_status_skips_self(client, db):
    admin = _admin(db)
    a, b = (make_user(db, status=AccountStatus.ATIVADA) for _ in range(2))
    r = client.post(
        "/admin/users-batch", json={"ids": [a.id, b.id, admin.id], "status": "desativada"}, headers=_h(admin)
    )
    assert r.status_code == 200
    assert r.json() == {"done": 2, "failed": [admin.id]}
    db.expire_all()
    assert a.status == AccountStatus.DESATIVADA


def test_batch_validates_input(client, db):
    admin = _admin(db)
    assert client.post("/admin/reports-batch", json={"ids": [], "action": "dismiss"}, headers=_h(admin)).status_code == 422
