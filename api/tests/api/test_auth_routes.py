"""Testes das rotas /auth/register e /auth/token."""
import pytest
from sqlalchemy import select

from app.models import AccountStatus, User

VALID = {"name": "Maria Silva", "email": "maria@teste.com", "password": "senha-forte-123"}


# ---------- POST /auth/register ----------
def test_register_ok(client):
    r = client.post("/auth/register", json=VALID)
    assert r.status_code == 201
    body = r.json()
    assert body["email"] == "maria@teste.com"
    assert body["name"] == "Maria Silva"
    assert "id" in body


def test_register_never_exposes_password(client):
    body = client.post("/auth/register", json=VALID).json()
    text = str(body).lower()
    assert "password" not in text
    assert "hash" not in text
    assert "senha-forte-123" not in text


def test_register_normalizes_email(client):
    r = client.post("/auth/register", json={**VALID, "email": "  MARIA@Teste.COM "})
    assert r.status_code == 201
    assert r.json()["email"] == "maria@teste.com"


def test_register_duplicate_email_409(client):
    assert client.post("/auth/register", json=VALID).status_code == 201
    r = client.post("/auth/register", json=VALID)
    assert r.status_code == 409
    assert r.json()["detail"] == "E-mail já cadastrado"


def test_register_duplicate_email_case_insensitive(client):
    client.post("/auth/register", json=VALID)
    r = client.post("/auth/register", json={**VALID, "email": "MARIA@TESTE.COM"})
    assert r.status_code == 409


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
def _register(client):
    assert client.post("/auth/register", json=VALID).status_code == 201


def _login(client, username, password):
    return client.post("/auth/token", data={"username": username, "password": password})


def test_login_ok(client):
    _register(client)
    r = _login(client, VALID["email"], VALID["password"])
    assert r.status_code == 200
    body = r.json()
    assert body["token_type"] == "bearer"
    assert body["access_token"]


def test_login_email_is_normalized(client):
    _register(client)
    assert _login(client, "  MARIA@teste.com ", VALID["password"]).status_code == 200


def test_login_wrong_password_401(client):
    _register(client)
    r = _login(client, VALID["email"], "senha-errada-123")
    assert r.status_code == 401
    assert r.headers["www-authenticate"] == "Bearer"


def test_login_unknown_email_401_same_message(client):
    _register(client)
    wrong_pw = _login(client, VALID["email"], "senha-errada-123")
    unknown = _login(client, "ninguem@teste.com", "qualquer-coisa")
    assert unknown.status_code == 401
    assert unknown.json() == wrong_pw.json()  # não revela se o e-mail existe


def test_login_inactive_account_401(client, db):
    _register(client)
    user = db.scalar(select(User).where(User.email == VALID["email"]))
    user.status = AccountStatus.DESATIVADA
    db.flush()
    assert _login(client, VALID["email"], VALID["password"]).status_code == 401


def test_login_missing_fields_422(client):
    assert client.post("/auth/token", data={"username": "a@b.com"}).status_code == 422


def test_login_rejects_json_body(client):
    r = client.post("/auth/token", json={"username": VALID["email"], "password": VALID["password"]})
    assert r.status_code == 422  # a rota espera formulário, não JSON


def test_full_flow_register_login_me(client):
    _register(client)
    token = _login(client, VALID["email"], VALID["password"]).json()["access_token"]
    r = client.get("/users/me", headers={"Authorization": f"Bearer {token}"})
    assert r.status_code == 200
    assert r.json()["email"] == VALID["email"]

