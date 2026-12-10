"""Painel de administração: acesso restrito, usuários, eventos e esportes."""
from datetime import UTC, datetime, timedelta

import pytest
from sqlalchemy import select

from app.core.security import create_access_token, verify_password
from app.models import AccountStatus, AuthToken, Event, PermissionType, Sport
from tests.factories import make_event, make_ticket, make_user

OK = {"status": AccountStatus.ATIVADA}


def _as(user):
    return {"Authorization": f"Bearer {create_access_token(user.id)}"}


@pytest.fixture
def admin(db):
    return make_user(db, permission=PermissionType.ADMINISTRADOR, **OK)


@pytest.fixture
def h(admin):
    return _as(admin)


# ---------- acesso ----------
@pytest.mark.parametrize(
    ("method", "path"),
    [("get", "/admin/stats"), ("get", "/admin/users"), ("get", "/admin/users/1"), ("post", "/admin/users"),
     ("patch", "/admin/users/1"), ("delete", "/admin/users/1"), ("get", "/admin/events"),
     ("post", "/admin/events/1/restore"), ("post", "/sports"), ("patch", "/sports/1"), ("delete", "/sports/1")],
)
def test_only_admins_reach_the_panel(client, db, method, path):
    anon = getattr(client, method)(path)
    assert anon.status_code == 401
    for perm in (PermissionType.COMUM, PermissionType.ORGANIZADOR):
        user = make_user(db, permission=perm, **OK)
        assert getattr(client, method)(path, headers=_as(user)).status_code == 403


# ---------- painel ----------
def test_stats_count_the_right_things(client, db, h):
    make_event(db, make_user(db, permission=PermissionType.ORGANIZADOR, **OK))
    body = client.get("/admin/stats", headers=h).json()
    assert body["admins"] >= 1 and body["organizers"] >= 1 and body["events_active"] >= 1
    assert set(body) == {"users", "organizers", "admins", "events_active", "events_upcoming", "registrations", "sports", "reports_open", "places_pending"}


# ---------- usuários ----------
def test_list_users_with_search_filters_and_counts(client, db, h):
    maria = make_user(db, name="Maria Admin Teste", email="maria.zz@teste.com", **OK)
    make_event(db, maria)
    make_user(db, name="Joao Outro", email="joao.zz@teste.com", permission=PermissionType.ORGANIZADOR, **OK)
    items = client.get("/admin/users?q=maria.zz", headers=h).json()["items"]
    assert [u["email"] for u in items] == ["maria.zz@teste.com"] and items[0]["events_count"] == 1
    org = client.get("/admin/users?permission=organizador&q=zz", headers=h).json()["items"]
    assert [u["email"] for u in org] == ["joao.zz@teste.com"]
    assert "password_hash" not in str(items)


def test_list_users_pagination_is_bounded(client, h):
    assert client.get("/admin/users?limit=51", headers=h).status_code == 422
    assert client.get("/admin/users?limit=5&offset=0", headers=h).json()["limit"] == 5


def test_create_user_is_active_verified_and_can_login(client, db, h):
    body = {"name": "Nova Pessoa", "email": "NOVA@teste.com", "password": "quadra-de-areia-77", "permission": "organizador"}
    r = client.post("/admin/users", json=body, headers=h)
    assert r.status_code == 201 and r.json()["email"] == "nova@teste.com"
    login = client.post("/auth/token", data={"username": "nova@teste.com", "password": body["password"]})
    assert login.status_code == 200
    assert client.post("/admin/users", json=body, headers=h).status_code == 409
    assert client.post("/admin/users", json={**body, "email": "x@teste.com", "password": "12345678"}, headers=h).status_code == 422


def test_update_user_changes_fields_and_password(client, db, h):
    user = make_user(db, **OK)
    r = client.patch(f"/admin/users/{user.id}", json={"name": "Nome Novo", "permission": "organizador", "password": "quadra-de-areia-77"}, headers=h)
    assert r.status_code == 200 and r.json()["permission"] == "organizador"
    db.refresh(user)
    assert verify_password("quadra-de-areia-77", user.password_hash) and user.password_changed_at is not None


def test_update_user_email_conflict_and_deactivate(client, db, h):
    a, b = make_user(db, **OK), make_user(db, **OK)
    assert client.patch(f"/admin/users/{a.id}", json={"email": b.email}, headers=h).status_code == 409
    assert client.patch(f"/admin/users/{a.id}", json={"status": "desativada"}, headers=h).status_code == 200
    assert client.get("/users/me", headers=_as(a)).status_code == 401  # perdeu o acesso na hora
    assert client.patch(f"/admin/users/{a.id}", json={"status": "excluida"}, headers=h).status_code == 422


def test_admin_cannot_demote_deactivate_or_delete_self(client, admin, h):
    assert client.patch(f"/admin/users/{admin.id}", json={"permission": "comum"}, headers=h).status_code == 409
    assert client.patch(f"/admin/users/{admin.id}", json={"status": "desativada"}, headers=h).status_code == 409
    assert client.delete(f"/admin/users/{admin.id}", headers=h).status_code == 409
    assert client.patch(f"/admin/users/{admin.id}", json={"name": "Meu Novo Nome"}, headers=h).status_code == 200


def test_delete_user_is_soft_and_frees_everything(client, db, h):
    owner = make_user(db, email="sai@teste.com", icon="/uploads/avatars/x.webp", **{**OK, "permission": PermissionType.ORGANIZADOR})
    event = make_event(db, owner)
    make_ticket(db, event)
    assert client.delete(f"/admin/users/{owner.id}", headers=h).status_code == 204
    db.refresh(owner)
    assert owner.status is AccountStatus.EXCLUIDA and owner.deleted_at is not None
    assert owner.email.endswith("@removido.invalid") and owner.icon is None and owner.name == "Usuário removido"
    assert db.get(Event, event.id).active is False  # eventos saem do ar, histórico fica
    assert client.get("/users/me", headers=_as(owner)).status_code == 401
    assert client.get(f"/admin/users/{owner.id}", headers=h).status_code == 404
    reuse = {"name": "Outra Pessoa", "email": "sai@teste.com", "password": "quadra-de-areia-77"}
    assert client.post("/admin/users", json=reuse, headers=h).status_code == 201  # e-mail liberado
    assert db.scalars(select(AuthToken).where(AuthToken.user_id == owner.id)).all() == []


def test_deleted_users_only_listed_when_asked(client, db, h):
    gone = make_user(db, status=AccountStatus.EXCLUIDA, email="g@teste.com")
    ids = [u["id"] for u in client.get("/admin/users?limit=50", headers=h).json()["items"]]
    assert gone.id not in ids
    ids = [u["id"] for u in client.get("/admin/users?status=excluida&limit=50", headers=h).json()["items"]]
    assert gone.id in ids


def test_unknown_user_404(client, h):
    assert client.get("/admin/users/99999999", headers=h).status_code == 404
    assert client.patch("/admin/users/99999999", json={"name": "Alguem Aqui"}, headers=h).status_code == 404
    assert client.delete("/admin/users/99999999", headers=h).status_code == 404


def test_extra_fields_are_rejected(client, db, h):
    user = make_user(db, **OK)
    assert client.patch(f"/admin/users/{user.id}", json={"password_hash": "x"}, headers=h).status_code == 422


# ---------- eventos ----------
def test_admin_lists_all_events_including_inactive_with_owner(client, db, h):
    owner = make_user(db, name="Dona Evento", **OK)
    live = make_event(db, owner, title="Evento Vivo ZZ")
    dead = make_event(db, owner, title="Evento Morto ZZ", active=False)
    t = make_ticket(db, live)
    t.sold = 3
    db.flush()
    items = client.get("/admin/events?q=ZZ", headers=h).json()["items"]
    assert {e["id"] for e in items} == {live.id, dead.id}
    row = next(e for e in items if e["id"] == live.id)
    assert row["owner"]["name"] == "Dona Evento" and row["tickets_sold"] == 3 and row["sport"]["name"]
    only_dead = client.get("/admin/events?q=ZZ&state=inactive", headers=h).json()["items"]
    assert [e["id"] for e in only_dead] == [dead.id]
    assert client.get("/admin/events?state=outro", headers=h).status_code == 422


def test_admin_can_edit_delete_and_restore_any_event(client, db, h):
    owner = make_user(db, permission=PermissionType.ORGANIZADOR, **OK)
    event = make_event(db, owner, starts_at=datetime.now(UTC) + timedelta(days=5), ends_at=datetime.now(UTC) + timedelta(days=5, hours=2))
    assert client.patch(f"/events/{event.id}", json={"title": "Titulo do Admin"}, headers=h).status_code == 200
    assert client.delete(f"/events/{event.id}", headers=h).status_code == 204
    assert client.get(f"/events/{event.id}").status_code == 404
    assert client.post(f"/admin/events/{event.id}/restore", headers=h).status_code == 204
    assert client.get(f"/events/{event.id}").json()["title"] == "Titulo do Admin"
    assert client.post("/admin/events/99999999/restore", headers=h).status_code == 404


# ---------- esportes ----------
def test_sport_create_rename_delete(client, db, h):
    r = client.post("/sports", json={"name": "  Escalada  "}, headers=h)
    assert r.status_code == 201 and r.json()["name"] == "Escalada"
    sid = r.json()["id"]
    assert client.post("/sports", json={"name": "Escalada"}, headers=h).status_code == 409
    assert client.patch(f"/sports/{sid}", json={"name": "Boulder"}, headers=h).json()["name"] == "Boulder"
    assert client.patch(f"/sports/{sid}", json={"name": "Futebol"}, headers=h).status_code == 409
    assert client.delete(f"/sports/{sid}", headers=h).status_code == 204
    assert db.get(Sport, sid) is None
    assert client.delete(f"/sports/{sid}", headers=h).status_code == 404


def test_sport_with_events_cannot_be_deleted(client, db, h):
    event = make_event(db)
    r = client.delete(f"/sports/{event.sport_id}", headers=h)
    assert r.status_code == 409 and "eventos" in r.json()["detail"]
    assert client.post("/sports", json={"name": "x"}, headers=h).status_code == 422
