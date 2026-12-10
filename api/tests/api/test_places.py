"""Pratique: mapa de locais, sugestões e moderação."""
import pytest

from app.core.security import create_access_token
from app.models import AccountStatus, PermissionType
from tests.factories import get_sport, make_user


def _h(user):
    return {"Authorization": f"Bearer {create_access_token(user.id)}"}


@pytest.fixture
def users(db):
    common = make_user(db, status=AccountStatus.ATIVADA)
    admin = make_user(db, status=AccountStatus.ATIVADA, permission=PermissionType.ADMINISTRADOR)
    return common, admin


def _body(db, **over):
    data = {
        "name": "Quadra do Parque", "address": "Rua das Flores, 100", "city": "Barueri", "uf": "sp",
        "lat": -23.51, "lng": -46.87, "description": "Quadra aberta", "sport_ids": [get_sport(db).id],
    }
    data.update(over)
    return data


def test_suggestion_is_pending_and_hidden_from_the_public_map(client, db, users):
    common, admin = users
    r = client.post("/places", json=_body(db), headers=_h(common))
    assert r.status_code == 201 and r.json()["status"] == "pendente" and r.json()["uf"] == "SP"
    assert client.get("/places").json() == []
    pending = client.get("/admin/places?status=pendente", headers=_h(admin)).json()
    assert len(pending) == 1 and pending[0]["submitted_by_name"] == common.name
    assert client.get("/admin/stats", headers=_h(admin)).json()["places_pending"] == 1


def test_approve_makes_it_public_and_filterable(client, db, users):
    common, admin = users
    pid = client.post("/places", json=_body(db), headers=_h(common)).json()["id"]
    assert client.post(f"/admin/places/{pid}", json={"action": "approve"}, headers=_h(admin)).status_code == 204
    assert [p["name"] for p in client.get("/places").json()] == ["Quadra do Parque"]
    sport = get_sport(db)
    assert len(client.get(f"/places?sport_id={sport.id}").json()) == 1
    assert client.get("/places?sport_id=999999").json() == []
    assert len(client.get("/places?uf=sp").json()) == 1 and client.get("/places?uf=rj").json() == []
    # o parâmetro status não abre os pendentes/recusados no mapa público
    assert len(client.get("/places?status=recusado").json()) == 1


def test_reject_and_delete(client, db, users):
    common, admin = users
    pid = client.post("/places", json=_body(db), headers=_h(common)).json()["id"]
    client.post(f"/admin/places/{pid}", json={"action": "reject"}, headers=_h(admin))
    assert client.get("/places").json() == []
    assert len(client.get("/admin/places?status=recusado", headers=_h(admin)).json()) == 1
    assert client.post(f"/admin/places/{pid}", json={"action": "delete"}, headers=_h(admin)).status_code == 204
    assert client.post(f"/admin/places/{pid}", json={"action": "delete"}, headers=_h(admin)).status_code == 404


def test_admin_created_place_is_approved_immediately(client, db, users):
    _, admin = users
    assert client.post("/places", json=_body(db), headers=_h(admin)).json()["status"] == "aprovado"
    assert len(client.get("/places").json()) == 1


def test_validation_and_permissions(client, db, users):
    common, _ = users
    assert client.post("/places", json=_body(db)).status_code == 401
    assert client.post("/places", json=_body(db, lat=95), headers=_h(common)).status_code == 422
    assert client.post("/places", json=_body(db, sport_ids=[]), headers=_h(common)).status_code == 422
    assert client.post("/places", json=_body(db, sport_ids=[999999]), headers=_h(common)).status_code == 422
    assert client.post("/places", json=_body(db, name="x"), headers=_h(common)).status_code == 422
    assert client.post("/places", json={**_body(db), "status": "aprovado"}, headers=_h(common)).status_code == 422
    assert client.get("/admin/places", headers=_h(common)).status_code == 403
    assert client.post("/admin/places/1", json={"action": "approve"}, headers=_h(common)).status_code == 403
