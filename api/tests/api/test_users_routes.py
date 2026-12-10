import pytest

"""Testes da rota GET /users/me."""
from datetime import timedelta

import jwt

from app.core.config import settings
from app.core.security import create_access_token
from app.models import AccountStatus
from tests.factories import make_user


def _auth(user):
    return {"Authorization": f"Bearer {create_access_token(user.id)}"}


def test_me_ok(client, db):
    user = make_user(db, name="João Teste", status=AccountStatus.ATIVADA)
    r = client.get("/users/me", headers=_auth(user))
    assert r.status_code == 200
    body = r.json()
    assert body["id"] == user.id
    assert body["email"] == user.email
    assert body["name"] == "João Teste"


def test_me_never_exposes_password(client, db):
    user = make_user(db, status=AccountStatus.ATIVADA)
    text = str(client.get("/users/me", headers=_auth(user)).json()).lower()
    assert "password" not in text
    assert "hash" not in text


def test_me_without_token_401(client):
    r = client.get("/users/me")
    assert r.status_code == 401
    assert r.headers["www-authenticate"] == "Bearer"


def test_me_garbage_token_401(client):
    r = client.get("/users/me", headers={"Authorization": "Bearer lixo"})
    assert r.status_code == 401


def test_me_wrong_scheme_401(client, db):
    user = make_user(db, status=AccountStatus.ATIVADA)
    token = create_access_token(user.id)
    r = client.get("/users/me", headers={"Authorization": f"Basic {token}"})
    assert r.status_code == 401


def test_me_expired_token_401(client, db):
    from datetime import UTC, datetime

    user = make_user(db, status=AccountStatus.ATIVADA)
    now = datetime.now(UTC)
    expired = jwt.encode(
        {"sub": str(user.id), "iat": now - timedelta(hours=2), "exp": now - timedelta(hours=1)},
        settings.secret_key,
        algorithm=settings.algorithm,
    )
    r = client.get("/users/me", headers={"Authorization": f"Bearer {expired}"})
    assert r.status_code == 401


def test_me_token_signed_with_other_key_401(client, db):
    from datetime import UTC, datetime

    user = make_user(db, status=AccountStatus.ATIVADA)
    now = datetime.now(UTC)
    forged = jwt.encode(
        {"sub": str(user.id), "iat": now, "exp": now + timedelta(minutes=5)},
        "outra-chave-qualquer-com-tamanho-suficiente-123",
        algorithm=settings.algorithm,
    )
    r = client.get("/users/me", headers={"Authorization": f"Bearer {forged}"})
    assert r.status_code == 401


def test_me_user_deleted_after_token_401(client, db):
    user = make_user(db, status=AccountStatus.ATIVADA)
    headers = _auth(user)
    db.delete(user)
    db.flush()
    assert client.get("/users/me", headers=headers).status_code == 401


def test_me_inactive_user_401(client, db):
    user = make_user(db, status=AccountStatus.DESATIVADA)
    assert client.get("/users/me", headers=_auth(user)).status_code == 401


# ---------- POST /users/me/organizer ----------
def test_common_user_becomes_organizer_with_one_click(client, db):
    from app.core.security import create_access_token
    from app.models import AccountStatus, PermissionType
    from tests.factories import make_user

    user = make_user(db, status=AccountStatus.ATIVADA, permission=PermissionType.COMUM)
    h = {"Authorization": f"Bearer {create_access_token(user.id)}"}
    r = client.post("/users/me/organizer", headers=h)
    assert r.status_code == 200 and r.json()["permission"] == "organizador"
    assert client.get("/users/me", headers=h).json()["permission"] == "organizador"  # persistiu
    # e já pode criar eventos
    assert client.post("/events", headers=h, json={}).status_code == 422  # passou da checagem de papel


@pytest.mark.parametrize("perm", ["ORGANIZADOR", "ADMINISTRADOR"])
def test_organizer_endpoint_never_downgrades(client, db, perm):
    from app.core.security import create_access_token
    from app.models import AccountStatus, PermissionType
    from tests.factories import make_user

    p = PermissionType[perm]
    user = make_user(db, status=AccountStatus.ATIVADA, permission=p)
    h = {"Authorization": f"Bearer {create_access_token(user.id)}"}
    assert client.post("/users/me/organizer", headers=h).json()["permission"] == p.value


def test_organizer_endpoint_requires_login(client):
    assert client.post("/users/me/organizer").status_code == 401


# ---------- PATCH /users/me ----------
def _mkuser(db, **kw):
    from app.core.security import create_access_token
    from app.models import AccountStatus
    from tests.factories import make_user

    user = make_user(db, status=AccountStatus.ATIVADA, **kw)
    return user, {"Authorization": f"Bearer {create_access_token(user.id)}"}


def test_update_profile_changes_only_sent_fields(client, db):
    from app.core.security import hash_password

    user, h = _mkuser(db, password_hash=hash_password("senha-forte-123"))
    old_email = user.email
    r = client.patch("/users/me", json={"name": "  Novo Nome  ", "birth_date": "2000-05-17"}, headers=h)
    assert r.status_code == 200
    assert r.json()["name"] == "Novo Nome" and r.json()["birth_date"] == "2000-05-17"
    assert r.json()["email"] == old_email
    assert client.get("/users/me", headers=h).json()["name"] == "Novo Nome"


def test_update_profile_no_longer_accepts_email(client, db):
    _, h = _mkuser(db)
    # o e-mail só muda pelo fluxo com senha + confirmação (POST /users/me/email)
    assert client.patch("/users/me", json={"email": "novo@exemplo.com"}, headers=h).status_code == 422


@pytest.mark.parametrize(
    "body",
    [
        {"name": "ab"},
        {"email": "nao-e-email"},
        {"birth_date": "2999-01-01"},
        {"permission": "administrador"},  # não dá para se promover por aqui
        {"password_hash": "x"},
        {"icon": "/uploads/x.webp"},
    ],
)
def test_update_profile_rejects_invalid_or_forbidden_fields(client, db, body):
    _, h = _mkuser(db)
    assert client.patch("/users/me", json=body, headers=h).status_code == 422


def test_update_profile_requires_login(client):
    assert client.patch("/users/me", json={"name": "Alguem"}).status_code == 401


# ---------- POST /users/me/password ----------
def test_change_password_flow(client, db):
    from app.core.security import hash_password
    user, h = _mkuser(db)
    user.password_hash = hash_password("senha-antiga-1")
    db.flush()
    bad = client.post("/users/me/password", json={"current_password": "errada", "new_password": "senha-nova-123"}, headers=h)
    assert bad.status_code == 400
    ok = client.post("/users/me/password", json={"current_password": "senha-antiga-1", "new_password": "senha-nova-123"}, headers=h)
    assert ok.status_code == 204
    login = lambda pw: client.post("/auth/token", data={"username": user.email, "password": pw}).status_code
    assert login("senha-nova-123") == 200
    assert login("senha-antiga-1") == 401


def test_change_password_validates_new_password_and_login(client, db):
    _, h = _mkuser(db)
    assert client.post("/users/me/password", json={"current_password": "x", "new_password": "curta"}, headers=h).status_code == 422
    assert client.post("/users/me/password", json={"current_password": "x", "new_password": "senha-nova-123"}).status_code == 401


def test_register_route_rejects_under_14_and_missing_birth_date(client):
    from datetime import date, timedelta
    base = {"name": "Maria Silva", "email": "nova@teste.com", "password": "senha-forte-123"}
    assert client.post("/auth/register", json=base).status_code == 422
    young = (date.today() - timedelta(days=365 * 13)).isoformat()
    r = client.post("/auth/register", json={**base, "birth_date": young})
    assert r.status_code == 422 and "14 anos" in str(r.json())


def test_profile_update_rejects_under_14(client, db):
    from datetime import date, timedelta
    _, h = _mkuser(db)
    young = (date.today() - timedelta(days=365 * 10)).isoformat()
    assert client.patch("/users/me", json={"birth_date": young}, headers=h).status_code == 422


# ---------- GET /users/me/events ----------
def test_my_events_lists_only_mine_newest_first_without_inactive(client, db):
    from datetime import UTC, datetime, timedelta

    from app.models import PermissionType
    from tests.factories import make_event

    me, h = _mkuser(db, permission=PermissionType.ORGANIZADOR)
    other, _ = _mkuser(db, permission=PermissionType.ORGANIZADOR)
    soon = make_event(db, owner=me, title="Primeiro")
    later = make_event(db, owner=me, title="Segundo", starts_at=datetime.now(UTC) + timedelta(days=30), ends_at=datetime.now(UTC) + timedelta(days=30, hours=2))
    make_event(db, owner=me, title="Desativado", active=False)
    make_event(db, owner=other, title="De outro")
    r = client.get("/users/me/events", headers=h)
    assert r.status_code == 200
    assert [e["id"] for e in r.json()] == [later.id, soon.id]


def test_my_events_requires_login_and_is_empty_for_new_user(client, db):
    assert client.get("/users/me/events").status_code == 401
    _, h = _mkuser(db)
    assert client.get("/users/me/events", headers=h).json() == []


# ---------- LGPD: aceite dos termos, exportação e exclusão da conta ----------
def test_register_requires_terms_acceptance_and_records_it(client, db):
    from sqlalchemy import select

    from app.models import User

    body = {"name": "Maria Silva", "email": "termos@teste.com", "password": "senha-forte-123", "birth_date": "2000-01-01"}
    assert client.post("/auth/register", json=body).status_code == 422
    assert client.post("/auth/register", json={**body, "accept_terms": False}).status_code == 422
    assert client.post("/auth/register", json={**body, "accept_terms": True}).status_code in (200, 201, 202)
    user = db.scalar(select(User).where(User.email == "termos@teste.com"))
    assert user.terms_accepted_at is not None and user.terms_version


def test_export_my_data(client, db):
    user, h = _mkuser(db)
    r = client.get("/users/me/export", headers=h)
    assert r.status_code == 200
    assert "attachment" in r.headers["content-disposition"]
    data = r.json()
    assert data["profile"]["email"] == user.email and data["registrations"] == []
    assert client.get("/users/me/export").status_code == 401


def test_delete_own_account_requires_password_and_erases_data(client, db):
    from app.core.security import hash_password

    user, h = _mkuser(db, password_hash=hash_password("senha-forte-123"))
    old_email = user.email
    assert client.post("/users/me/delete", json={"password": "errada-123"}, headers=h).status_code == 400
    assert client.post("/users/me/delete", json={"password": "senha-forte-123"}, headers=h).status_code == 204
    db.refresh(user)
    assert user.status.value == "excluida" and user.email != old_email and user.name == "Usuário removido"
    assert client.get("/users/me", headers=h).status_code == 401  # o acesso acaba na hora


def test_last_admin_cannot_delete_own_account(client, db):
    from app.core.security import create_access_token, hash_password
    from app.models import AccountStatus, PermissionType
    from tests.factories import make_user

    admin = make_user(db, permission=PermissionType.ADMINISTRADOR, status=AccountStatus.ATIVADA, password_hash=hash_password("senha-forte-123"))
    h = {"Authorization": f"Bearer {create_access_token(admin.id)}"}
    r = client.post("/users/me/delete", json={"password": "senha-forte-123"}, headers=h)
    assert r.status_code == 409
