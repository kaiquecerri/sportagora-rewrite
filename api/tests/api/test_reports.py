"""Denúncias de eventos e moderação pelo admin."""
import pytest

from app.core.security import create_access_token
from app.models import AccountStatus, Event, PermissionType
from tests.factories import make_event, make_user


def _h(user):
    return {"Authorization": f"Bearer {create_access_token(user.id)}"}


@pytest.fixture
def scene(db):
    owner = make_user(db, status=AccountStatus.ATIVADA, permission=PermissionType.ORGANIZADOR)
    event = make_event(db, owner=owner)
    a = make_user(db, status=AccountStatus.ATIVADA)
    b = make_user(db, status=AccountStatus.ATIVADA)
    admin = make_user(db, status=AccountStatus.ATIVADA, permission=PermissionType.ADMINISTRADOR)
    return owner, event, a, b, admin


def test_report_requires_login_and_valid_reason(client, scene):
    _, event, a, _, _ = scene
    url = f"/events/{event.id}/reports"
    assert client.post(url, json={"reason": "spam"}).status_code == 401
    assert client.post(url, json={"reason": "inventado"}, headers=_h(a)).status_code == 422
    assert client.post(url, json={"reason": "spam", "details": "x" * 501}, headers=_h(a)).status_code == 422
    assert client.post(url, json={"reason": "spam", "campo": 1}, headers=_h(a)).status_code == 422
    assert client.post(url, json={"reason": "spam", "details": " link suspeito "}, headers=_h(a)).status_code == 201


def test_cannot_report_twice_own_or_missing_event(client, scene):
    owner, event, a, _, _ = scene
    url = f"/events/{event.id}/reports"
    assert client.post(url, json={"reason": "ilegal"}, headers=_h(a)).status_code == 201
    assert client.post(url, json={"reason": "ilegal"}, headers=_h(a)).status_code == 409
    assert client.post(url, json={"reason": "ilegal"}, headers=_h(owner)).status_code == 409
    assert client.post("/events/999999/reports", json={"reason": "spam"}, headers=_h(a)).status_code == 404


def test_admin_lists_and_dismisses(client, scene):
    _, event, a, b, admin = scene
    client.post(f"/events/{event.id}/reports", json={"reason": "enganoso"}, headers=_h(a))
    client.post(f"/events/{event.id}/reports", json={"reason": "spam"}, headers=_h(b))
    page = client.get("/admin/reports", headers=_h(admin)).json()
    assert page["total"] == 2 and page["items"][0]["open_for_event"] == 2
    assert page["items"][0]["event_title"] == event.title
    assert client.get("/admin/stats", headers=_h(admin)).json()["reports_open"] == 2
    rid = page["items"][0]["id"]
    assert client.post(f"/admin/reports/{rid}", json={"action": "dismiss"}, headers=_h(admin)).status_code == 204
    assert client.get("/admin/reports", headers=_h(admin)).json()["total"] == 1
    assert client.get("/admin/reports?status=descartada", headers=_h(admin)).json()["total"] == 1


def test_remove_event_takes_it_down_and_resolves_all(client, db, scene):
    _, event, a, b, admin = scene
    client.post(f"/events/{event.id}/reports", json={"reason": "ilegal"}, headers=_h(a))
    client.post(f"/events/{event.id}/reports", json={"reason": "ofensivo"}, headers=_h(b))
    rid = client.get("/admin/reports", headers=_h(admin)).json()["items"][0]["id"]
    assert client.post(f"/admin/reports/{rid}", json={"action": "remove_event"}, headers=_h(admin)).status_code == 204
    db.refresh(event)
    assert event.active is False
    assert client.get("/admin/reports", headers=_h(admin)).json()["total"] == 0
    assert client.get("/admin/reports?status=resolvida", headers=_h(admin)).json()["total"] == 2
    # evento removido não recebe novas denúncias
    late = make_user(db, status=AccountStatus.ATIVADA)
    assert client.post(f"/events/{event.id}/reports", json={"reason": "spam"}, headers=_h(late)).status_code == 404
    assert db.get(Event, event.id).active is False


def test_reports_admin_routes_are_admin_only(client, scene):
    _, _, a, _, _ = scene
    assert client.get("/admin/reports").status_code == 401
    assert client.get("/admin/reports", headers=_h(a)).status_code == 403
    assert client.post("/admin/reports/1", json={"action": "dismiss"}, headers=_h(a)).status_code == 403


def test_admin_unknown_report_is_404(client, scene):
    *_, admin = scene
    assert client.post("/admin/reports/999999", json={"action": "dismiss"}, headers=_h(admin)).status_code == 404
