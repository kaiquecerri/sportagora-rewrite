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
