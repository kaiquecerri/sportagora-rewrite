"""Busca salva: aviso quando um evento novo bate com o filtro salvo."""
from app.core.security import create_access_token
from app.models import AccountStatus, Notification, PermissionType
from tests.factories import get_sport, make_user


def _h(user):
    return {"Authorization": f"Bearer {create_access_token(user.id)}"}


def _user(db, **kw):
    return make_user(db, status=AccountStatus.ATIVADA, **kw)


def _organizer(db, **kw):
    return _user(db, permission=PermissionType.ORGANIZADOR, **kw)


def _create_event(client, organizer, sport_id, title, uf="SP", city="Barueri"):
    address = {"cep": "06454000", "street": "Av. Teste", "district": "Centro", "house_number": "1", "uf": uf, "city": city}
    return client.post(
        "/events",
        json={
            "sport_id": sport_id, "title": title, "description": "descrição válida",
            "starts_at": "2027-06-01T10:00:00Z", "ends_at": "2027-06-01T14:00:00Z", "address": address,
        },
        headers=_h(organizer),
    )


def test_create_list_and_delete_saved_search(client, db):
    user = _user(db)
    sport = get_sport(db)
    r = client.post("/users/me/saved-searches", json={"sport_id": sport.id, "city": "Barueri"}, headers=_h(user))
    assert r.status_code == 201
    saved_id = r.json()["id"]

    mine = client.get("/users/me/saved-searches", headers=_h(user)).json()
    assert len(mine) == 1 and mine[0]["id"] == saved_id

    assert client.delete(f"/users/me/saved-searches/{saved_id}", headers=_h(user)).status_code == 204
    assert client.get("/users/me/saved-searches", headers=_h(user)).json() == []
    assert client.delete(f"/users/me/saved-searches/{saved_id}", headers=_h(user)).status_code == 404


def test_requires_at_least_one_filter(client, db):
    user = _user(db)
    r = client.post("/users/me/saved-searches", json={}, headers=_h(user))
    assert r.status_code == 422


def test_matching_new_event_notifies_the_saver(client, db):
    organizer = _organizer(db)
    fan = _user(db)
    sport = get_sport(db, "Futebol")
    client.post("/users/me/saved-searches", json={"sport_id": sport.id, "uf": "sp"}, headers=_h(fan))

    _create_event(client, organizer, sport.id, "Pelada de domingo", uf="SP")
    titles = [n.title for n in db.query(Notification).filter(Notification.user_id == fan.id)]
    assert any("alerta de busca" in t for t in titles)


def test_non_matching_event_does_not_notify(client, db):
    organizer = _organizer(db)
    fan = _user(db)
    sport = get_sport(db, "Futebol")
    client.post("/users/me/saved-searches", json={"sport_id": sport.id, "city": "Rio de Janeiro"}, headers=_h(fan))

    _create_event(client, organizer, sport.id, "Pelada em Barueri", city="Barueri")
    assert db.query(Notification).filter(Notification.user_id == fan.id).count() == 0


def test_organizer_is_not_notified_about_their_own_event(client, db):
    organizer = _organizer(db)
    sport = get_sport(db, "Futebol")
    client.post("/users/me/saved-searches", json={"sport_id": sport.id}, headers=_h(organizer))
    _create_event(client, organizer, sport.id, "Meu próprio evento")
    assert db.query(Notification).filter(Notification.user_id == organizer.id).count() == 0


def test_saved_search_limit(client, db):
    user = _user(db)
    for i in range(10):
        r = client.post("/users/me/saved-searches", json={"q": f"busca{i}"}, headers=_h(user))
        assert r.status_code == 201
    r = client.post("/users/me/saved-searches", json={"q": "mais uma"}, headers=_h(user))
    assert r.status_code == 409
