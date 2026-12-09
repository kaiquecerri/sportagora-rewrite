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
    user, h = _mkuser(db)
    old_email = user.email
    r = client.patch("/users/me", json={"name": "  Novo Nome  ", "birth_date": "2000-05-17"}, headers=h)
    assert r.status_code == 200
    assert r.json()["name"] == "Novo Nome" and r.json()["birth_date"] == "2000-05-17"
    assert r.json()["email"] == old_email
    assert client.get("/users/me", headers=h).json()["name"] == "Novo Nome"


def test_update_profile_email_is_normalized_and_unique(client, db):
    _, h = _mkuser(db)
    other, _ = _mkuser(db)
    assert client.patch("/users/me", json={"email": other.email}, headers=h).status_code == 409
    r = client.patch("/users/me", json={"email": "NOVO@Exemplo.COM"}, headers=h)
    assert r.status_code == 200 and r.json()["email"] == "novo@exemplo.com"
    # o próprio e-mail de novo não é conflito
    assert client.patch("/users/me", json={"email": "novo@exemplo.com"}, headers=h).status_code == 200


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
