"""Sessão por cookies httpOnly + refresh token com rotação."""
from datetime import UTC, datetime, timedelta

from app.core.security import hash_password
from app.models import AccountStatus, RefreshToken
from tests.factories import make_user

PASSWORD = "Senha-Forte-123!"


def _login(client, db):
    user = make_user(db, status=AccountStatus.ATIVADA, password_hash=hash_password(PASSWORD))
    r = client.post("/auth/token", data={"username": user.email, "password": PASSWORD})
    assert r.status_code == 200
    return user, r


def _csrf(client):
    return {"X-CSRF-Token": client.cookies.get("sa_csrf")}


def test_login_sets_httponly_cookies(client, db):
    _, r = _login(client, db)
    raw = r.headers.get_list("set-cookie")
    assert len(raw) == 3
    access = next(c for c in raw if c.startswith("sa_access="))
    refresh = next(c for c in raw if c.startswith("sa_refresh="))
    csrf = next(c for c in raw if c.startswith("sa_csrf="))
    assert "HttpOnly" in access and "HttpOnly" in refresh and "HttpOnly" not in csrf
    assert "samesite=lax" in access.lower()
    assert client.get("/users/me").status_code == 200  # só com o cookie, sem cabeçalho Authorization


def test_cookie_session_requires_csrf_header_on_writes(client, db):
    _login(client, db)
    body = {"current_password": PASSWORD, "new_password": "Outra-Senha-456!"}
    assert client.post("/users/me/password", json=body).status_code == 403
    assert client.post("/users/me/password", json=body, headers={"X-CSRF-Token": "errado"}).status_code == 403
    assert client.post("/users/me/password", json=body, headers=_csrf(client)).status_code == 204
    # a sessão que trocou a senha continua valendo (cookies novos)
    assert client.get("/users/me").status_code == 200


def test_refresh_rotates_and_old_token_stops_working(client, db):
    _login(client, db)
    old = client.cookies.get("sa_refresh")
    r = client.post("/auth/refresh")
    assert r.status_code == 200 and r.json()["access_token"]
    new = client.cookies.get("sa_refresh")
    assert new and new != old
    assert client.get("/users/me").status_code == 200
    # reaproveitar o token antigo (dentro da janela de 15 s) só falha, sem derrubar a sessão nova
    client.cookies.set("sa_refresh", old)
    assert client.post("/auth/refresh").status_code == 401


def test_reuse_outside_grace_revokes_the_whole_family(client, db):
    _, _ = _login(client, db)
    old = client.cookies.get("sa_refresh")
    client.post("/auth/refresh")
    newest = client.cookies.get("sa_refresh")
    row = db.query(RefreshToken).filter(RefreshToken.revoked_at.is_not(None)).one()
    row.revoked_at = datetime.now(UTC) - timedelta(minutes=5)
    db.flush()
    client.cookies.set("sa_refresh", old)
    assert client.post("/auth/refresh").status_code == 401  # roubo detectado
    client.cookies.set("sa_refresh", newest)
    assert client.post("/auth/refresh").status_code == 401  # a família inteira foi revogada


def test_refresh_without_cookie_or_garbage(client, db):
    assert client.post("/auth/refresh").status_code == 401
    client.cookies.set("sa_refresh", "lixo")
    assert client.post("/auth/refresh").status_code == 401


def test_expired_refresh_is_rejected(client, db):
    _login(client, db)
    row = db.query(RefreshToken).one()
    row.expires_at = datetime.now(UTC) - timedelta(seconds=1)
    db.flush()
    assert client.post("/auth/refresh").status_code == 401


def test_logout_revokes_and_clears(client, db):
    _login(client, db)
    old = client.cookies.get("sa_refresh")
    r = client.post("/auth/logout")
    assert r.status_code == 204
    assert client.cookies.get("sa_access") is None
    client.cookies.set("sa_refresh", old)
    assert client.post("/auth/refresh").status_code == 401
    assert client.post("/auth/logout").status_code == 204  # sem sessão também responde 204


def test_disabled_user_cannot_refresh(client, db):
    user, _ = _login(client, db)
    user.status = AccountStatus.DESATIVADA
    db.flush()
    assert client.post("/auth/refresh").status_code == 401


def test_password_reset_kills_refresh_tokens(client, db):
    user, _ = _login(client, db)
    user.password_changed_at = datetime.now(UTC) + timedelta(seconds=5)
    db.flush()
    assert client.post("/auth/refresh").status_code == 401


def test_bearer_header_still_works_without_csrf(client, db):
    user, r = _login(client, db)
    client.cookies.clear()
    h = {"Authorization": f"Bearer {r.json()['access_token']}"}
    body = {"current_password": PASSWORD, "new_password": "Outra-Senha-456!"}
    assert client.post("/users/me/password", json=body, headers=h).status_code == 204
