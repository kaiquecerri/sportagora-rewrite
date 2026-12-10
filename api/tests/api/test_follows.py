"""Seguir organizador: aviso quando ele publica um evento novo."""
from app.core.security import create_access_token
from app.models import AccountStatus, Notification, PermissionType
from tests.factories import get_sport, make_user


def _h(user):
    return {"Authorization": f"Bearer {create_access_token(user.id)}"}


def _user(db, **kw):
    return make_user(db, status=AccountStatus.ATIVADA, **kw)


def _organizer(db, **kw):
    return _user(db, permission=PermissionType.ORGANIZADOR, **kw)


def test_get_organizer_profile(client, db):
    organizer = _organizer(db, name="Clube de Corrida")
    r = client.get(f"/organizers/{organizer.id}")
    assert r.status_code == 200
    assert r.json() == {"id": organizer.id, "name": "Clube de Corrida", "following": False}

    participant = _user(db)
    assert client.get(f"/organizers/{participant.id}").status_code == 404  # não é organizador
    assert client.get("/organizers/999999").status_code == 404


def test_follow_unfollow_and_list(client, db):
    organizer = _organizer(db, name="Clube de Corrida")
    fan = _user(db)

    assert client.get(f"/organizers/{organizer.id}/follow", headers=_h(fan)).json() == {"following": False}
    assert client.put(f"/organizers/{organizer.id}/follow", headers=_h(fan)).status_code == 204
    assert client.put(f"/organizers/{organizer.id}/follow", headers=_h(fan)).status_code == 204  # idempotente
    assert client.get(f"/organizers/{organizer.id}/follow", headers=_h(fan)).json() == {"following": True}

    mine = client.get("/users/me/following", headers=_h(fan)).json()
    assert mine == [{"id": organizer.id, "name": "Clube de Corrida", "following": True}]

    assert client.delete(f"/organizers/{organizer.id}/follow", headers=_h(fan)).status_code == 204
    assert client.get("/users/me/following", headers=_h(fan)).json() == []


def test_following_an_organizer_notifies_on_new_event(client, db):
    organizer = _organizer(db, name="Clube de Corrida")
    fan, stranger = _user(db), _user(db)
    client.put(f"/organizers/{organizer.id}/follow", headers=_h(fan))

    address = {
        "cep": "06454000", "street": "Av. Teste", "district": "Centro", "house_number": "1",
        "uf": "SP", "city": "Barueri",
    }
    sport = get_sport(db)
    r = client.post(
        "/events",
        json={
            "sport_id": sport.id, "title": "Corrida Nova", "description": "descrição válida",
            "starts_at": "2027-06-01T10:00:00Z", "ends_at": "2027-06-01T14:00:00Z", "address": address,
        },
        headers=_h(organizer),
    )
    assert r.status_code == 201, r.text
    titles_fan = [n.title for n in db.query(Notification).filter(Notification.user_id == fan.id)]
    assert any("Novo evento" in t for t in titles_fan)
    assert db.query(Notification).filter(Notification.user_id == stranger.id).count() == 0


def test_cannot_follow_yourself_breaks_nothing(client, db):
    organizer = _organizer(db)
    assert client.put(f"/organizers/{organizer.id}/follow", headers=_h(organizer)).status_code == 204
    assert client.get("/users/me/following", headers=_h(organizer)).json() == []
