"""Testes das rotas /auth/register e /auth/token."""
from datetime import UTC, datetime

import pytest
from sqlalchemy import func, select

from app.models import AccountStatus, User

VALID = {
    "name": "Maria Silva",
    "email": "maria@teste.com",
    "password": "senha-forte-123",
    "birth_date": "2000-01-01", "accept_terms": True,
}


# ---------- POST /auth/register ----------
def _user(db, email=VALID["email"]):
    return db.scalar(select(User).where(User.email == email))


def test_register_ok_creates_inactive_until_email_is_confirmed(client, db):
    r = client.post("/auth/register", json=VALID)
    assert r.status_code == 202
    assert "e-mail" in r.json()["message"]
    user = _user(db)
    assert user is not None and user.email_verified_at is None


def test_register_never_exposes_account_data(client):
    text = client.post("/auth/register", json=VALID).text.lower()
    for forbidden in ("password", "hash", "senha-forte-123", "maria@teste.com", "id"):
        assert forbidden not in text.replace("message", "")


def test_register_normalizes_email(client, db):
    assert client.post("/auth/register", json={**VALID, "email": "  MARIA@Teste.COM "}).status_code == 202
    assert _user(db) is not None


def test_register_duplicate_email_looks_identical_and_warns_the_owner(client, db):
    from app.services import mailer

    first = client.post("/auth/register", json=VALID)
    mailer.outbox.clear()
    second = client.post("/auth/register", json={**VALID, "name": "Outra Pessoa"})
    assert second.status_code == first.status_code == 202
    assert second.json() == first.json()  # não revela que o e-mail já existe
    assert db.scalar(select(func.count()).select_from(User).where(User.email == VALID["email"])) == 1
    assert mailer.outbox[-1].to == VALID["email"] and "já tem uma conta" in mailer.outbox[-1].subject.lower()


def test_register_duplicate_email_case_insensitive(client, db):
    client.post("/auth/register", json=VALID)
    assert client.post("/auth/register", json={**VALID, "email": "MARIA@TESTE.COM"}).status_code == 202
    assert db.scalar(select(func.count()).select_from(User).where(User.email == VALID["email"])) == 1


@pytest.mark.parametrize(
    "override",
    [
        {"email": "nao-e-email"},
        {"password": "curta"},
        {"name": "ab"},
        {"birth_date": "2999-01-01"},
        {"campo_extra": "x"},
    ],
)
def test_register_invalid_payload_422(client, override):
    assert client.post("/auth/register", json={**VALID, **override}).status_code == 422


@pytest.mark.parametrize("missing", ["name", "email", "password"])
def test_register_missing_field_422(client, missing):
    payload = {k: v for k, v in VALID.items() if k != missing}
    assert client.post("/auth/register", json=payload).status_code == 422


def test_register_cannot_set_permission(client):
    r = client.post("/auth/register", json={**VALID, "permission": "administrador"})
    assert r.status_code == 422


# ---------- POST /auth/token ----------
def _register(client, db, verified=True):
    assert client.post("/auth/register", json=VALID).status_code == 202
    if verified:
        user = _user(db)
        user.email_verified_at = datetime.now(UTC)
        db.flush()


def _login(client, username, password):
    return client.post("/auth/token", data={"username": username, "password": password})


def test_login_ok(client, db):
    _register(client, db)
    r = _login(client, VALID["email"], VALID["password"])
    assert r.status_code == 200
    body = r.json()
    assert body["token_type"] == "bearer"
    assert body["access_token"]


def test_login_email_is_normalized(client, db):
    _register(client, db)
    assert _login(client, "  MARIA@teste.com ", VALID["password"]).status_code == 200


def test_login_wrong_password_401(client, db):
    _register(client, db)
    r = _login(client, VALID["email"], "senha-errada-123")
    assert r.status_code == 401
    assert r.headers["www-authenticate"] == "Bearer"


def test_login_unknown_email_401_same_message(client, db):
    _register(client, db)
    wrong_pw = _login(client, VALID["email"], "senha-errada-123")
    unknown = _login(client, "ninguem@teste.com", "qualquer-coisa")
    assert unknown.status_code == 401
    assert unknown.json() == wrong_pw.json()  # não revela se o e-mail existe


def test_login_unverified_email_is_refused_only_with_the_right_password(client, db):
    _register(client, db, verified=False)
    assert _login(client, VALID["email"], VALID["password"]).status_code == 403
    assert _login(client, VALID["email"], "senha-errada-123").status_code == 401


def test_login_inactive_account_401(client, db):
    _register(client, db)
    user = db.scalar(select(User).where(User.email == VALID["email"]))
    user.status = AccountStatus.DESATIVADA
    db.flush()
    assert _login(client, VALID["email"], VALID["password"]).status_code == 401


def test_login_missing_fields_422(client):
    assert client.post("/auth/token", data={"username": "a@b.com"}).status_code == 422


def test_login_rejects_json_body(client):
    r = client.post("/auth/token", json={"username": VALID["email"], "password": VALID["password"]})
    assert r.status_code == 422  # a rota espera formulário, não JSON


def test_full_flow_register_login_me(client, db):
    _register(client, db)
    token = _login(client, VALID["email"], VALID["password"]).json()["access_token"]
    r = client.get("/users/me", headers={"Authorization": f"Bearer {token}"})
    assert r.status_code == 200
    assert r.json()["email"] == VALID["email"]

