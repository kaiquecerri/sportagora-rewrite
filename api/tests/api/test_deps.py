"""Testa as dependências de autorização (deps.py) com um mini app isolado."""
import pytest
from fastapi import APIRouter, Depends, FastAPI
from fastapi.testclient import TestClient

from app.api.deps import (
    CurrentAdmin,
    CurrentOrganizer,
    CurrentUser,
    DbSession,
    require_admin,
    require_organizer,
)
from app.core.security import create_access_token
from app.db.session import get_db
from app.models import AccountStatus, PermissionType
from tests.factories import make_user

mini = FastAPI()


@mini.get("/me")
def me(user: CurrentUser, db: DbSession):
    return {"id": user.id}


@mini.get("/org")
def org(user: CurrentOrganizer):
    return {"id": user.id}


@mini.get("/adm")
def adm(user: CurrentAdmin):
    return {"id": user.id}


@mini.get("/dec-org", dependencies=[Depends(require_organizer)])
def dec_org():
    return {"ok": True}


_panel = APIRouter(prefix="/panel", dependencies=[Depends(require_admin)])


@_panel.get("/a")
def panel_a():
    return {"ok": True}


mini.include_router(_panel)

C, O, A = PermissionType.COMUM, PermissionType.ORGANIZADOR, PermissionType.ADMINISTRADOR


@pytest.fixture
def mini_client(db):
    def override():
        yield db

    mini.dependency_overrides[get_db] = override
    with TestClient(mini) as c:
        yield c
    mini.dependency_overrides.clear()


def _headers(user):
    return {"Authorization": f"Bearer {create_access_token(user.id)}"}


@pytest.mark.parametrize(
    ("path", "permission", "expected"),
    [
        ("/me", C, 200), ("/me", O, 200), ("/me", A, 200),
        ("/org", C, 403), ("/org", O, 200), ("/org", A, 200),
        ("/adm", C, 403), ("/adm", O, 403), ("/adm", A, 200),
        ("/dec-org", C, 403), ("/dec-org", O, 200), ("/dec-org", A, 200),
        ("/panel/a", C, 403), ("/panel/a", O, 403), ("/panel/a", A, 200),
    ],
)
def test_role_matrix(mini_client, db, path, permission, expected):
    user = make_user(db, status=AccountStatus.ATIVADA, permission=permission)
    assert mini_client.get(path, headers=_headers(user)).status_code == expected


@pytest.mark.parametrize("path", ["/me", "/org", "/adm", "/dec-org", "/panel/a"])
def test_no_token_401(mini_client, path):
    r = mini_client.get(path)
    assert r.status_code == 401
    assert r.headers["www-authenticate"] == "Bearer"


def test_role_is_read_from_db_not_token(mini_client, db):
    """Rebaixado depois de receber o token: perde o acesso na hora."""
    user = make_user(db, status=AccountStatus.ATIVADA, permission=A)
    headers = _headers(user)
    assert mini_client.get("/adm", headers=headers).status_code == 200
    user.permission = C
    db.flush()
    assert mini_client.get("/adm", headers=headers).status_code == 403


def test_inactive_admin_gets_401(mini_client, db):
    user = make_user(db, status=AccountStatus.DESATIVADA, permission=A)
    assert mini_client.get("/adm", headers=_headers(user)).status_code == 401


def test_health_ready_checks_the_database(client, monkeypatch):
    assert client.get("/health/ready").json() == {"status": "ok", "worker": "desligado"}
    assert client.get("/health").json() == {"status": "ok"}

    from sqlalchemy.exc import OperationalError

    from app import main

    class Broken:
        def __enter__(self):
            raise OperationalError("SELECT 1", {}, Exception("down"))

        def __exit__(self, *a):
            return False

    monkeypatch.setattr(main, "SessionLocal", lambda: Broken())
    r = client.get("/health/ready")
    assert r.status_code == 503 and r.json()["status"] == "db-indisponivel"


def test_sitemap_lists_pages_and_future_events(client, db):
    from tests.factories import make_event

    event = make_event(db)
    r = client.get("/sitemap.xml")
    assert r.status_code == 200 and r.headers["content-type"].startswith("application/xml")
    assert "<urlset" in r.text and "/pratique</loc>" in r.text
    assert f"/events/{event.id}</loc>" in r.text
