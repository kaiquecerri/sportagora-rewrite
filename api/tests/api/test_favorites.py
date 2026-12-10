"""Favoritos: salvar, remover (idempotente) e listar."""
from app.core.security import create_access_token
from app.models import AccountStatus, PermissionType
from tests.factories import make_event, make_user


def _h(user):
    return {"Authorization": f"Bearer {create_access_token(user.id)}"}


def test_favorite_list_and_remove(client, db):
    owner = make_user(db, status=AccountStatus.ATIVADA, permission=PermissionType.ORGANIZADOR)
    me = make_user(db, status=AccountStatus.ATIVADA)
    e1, e2 = make_event(db, owner=owner, title="Um"), make_event(db, owner=owner, title="Dois")
    assert client.put(f"/events/{e1.id}/favorite", headers=_h(me)).status_code == 204
    assert client.put(f"/events/{e1.id}/favorite", headers=_h(me)).status_code == 204  # idempotente
    assert client.put(f"/events/{e2.id}/favorite", headers=_h(me)).status_code == 204
    titles = [e["title"] for e in client.get("/users/me/favorites", headers=_h(me)).json()]
    assert titles == ["Dois", "Um"]  # último salvo primeiro
    assert client.delete(f"/events/{e1.id}/favorite", headers=_h(me)).status_code == 204
    assert client.delete(f"/events/{e1.id}/favorite", headers=_h(me)).status_code == 204
    assert [e["title"] for e in client.get("/users/me/favorites", headers=_h(me)).json()] == ["Dois"]
    assert client.get("/users/me/favorites", headers=_h(owner)).json() == []  # cada um vê os seus


def test_favorite_rules(client, db):
    owner = make_user(db, status=AccountStatus.ATIVADA, permission=PermissionType.ORGANIZADOR)
    me = make_user(db, status=AccountStatus.ATIVADA)
    hidden = make_event(db, owner=owner, active=False)
    assert client.put("/events/999999/favorite", headers=_h(me)).status_code == 404
    assert client.put(f"/events/{hidden.id}/favorite", headers=_h(me)).status_code == 404
    assert client.put(f"/events/{hidden.id}/favorite").status_code == 401
    assert client.get("/users/me/favorites").status_code == 401
