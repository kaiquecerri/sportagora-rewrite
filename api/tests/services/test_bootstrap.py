"""Admin inicial criado na subida da API."""
from contextlib import contextmanager

import pytest
from fastapi.testclient import TestClient
from pydantic import ValidationError
from sqlalchemy import func, select

from app.core.config import settings
from app.core.security import verify_password
from app.db.session import get_db
from app.main import app
from app.models import AccountStatus, PermissionType, User
from app.services import bootstrap
from tests.factories import make_user

EMAIL = "admin.inicial@teste.com"
PASSWORD = "senha-admin-123"


def _count(db, email=EMAIL):
    return db.scalar(select(func.count()).select_from(User).where(User.email == email))


# ---------- ensure_admin ----------
def test_creates_an_active_admin_with_hashed_password(db):
    user, created = bootstrap.ensure_admin(db, email=EMAIL, password=PASSWORD, name="Chefe")
    assert created is True
    assert user.permission is PermissionType.ADMINISTRADOR
    assert user.status is AccountStatus.ATIVADA
    assert user.name == "Chefe"
    assert user.password_hash != PASSWORD
    assert verify_password(PASSWORD, user.password_hash)


def test_email_is_normalized(db):
    user, _ = bootstrap.ensure_admin(db, email="  Admin.Inicial@TESTE.com ", password=PASSWORD, name="Chefe")
    assert user.email == EMAIL


def test_is_idempotent_and_never_changes_the_existing_account(db):
    first, _ = bootstrap.ensure_admin(db, email=EMAIL, password=PASSWORD, name="Chefe")
    old_hash = first.password_hash
    second, created = bootstrap.ensure_admin(db, email=EMAIL, password="outra-senha-456", name="Outro")
    assert created is False
    assert second.id == first.id
    assert _count(db) == 1
    assert second.password_hash == old_hash  # trocar ADMIN_PASSWORD depois não muda a senha
    assert second.name == "Chefe"


def test_existing_common_account_is_not_promoted(db):
    make_user(db, email=EMAIL, status=AccountStatus.ATIVADA, permission=PermissionType.COMUM)
    user, created = bootstrap.ensure_admin(db, email=EMAIL, password=PASSWORD, name="Chefe")
    assert created is False
    assert user.permission is PermissionType.COMUM


@pytest.mark.parametrize(
    "override",
    [{"email": "nao-e-email"}, {"password": "curta"}, {"name": "ab"}],
)
def test_invalid_data_is_rejected(db, override):
    data = {"email": EMAIL, "password": PASSWORD, "name": "Chefe", **override}
    with pytest.raises(ValidationError):
        bootstrap.ensure_admin(db, **data)
    assert _count(db) == 0


def test_losing_the_race_to_another_instance_is_not_an_error(db, monkeypatch):
    winner = make_user(db, email=EMAIL, status=AccountStatus.ATIVADA, permission=PermissionType.ADMINISTRADOR)
    real_scalar = db.scalar
    calls = {"n": 0}

    def scalar_blind_first_time(*args, **kwargs):
        calls["n"] += 1
        return None if calls["n"] == 1 else real_scalar(*args, **kwargs)

    monkeypatch.setattr(db, "scalar", scalar_blind_first_time)  # a checagem inicial "não vê" o outro
    user, created = bootstrap.ensure_admin(db, email=EMAIL, password=PASSWORD, name="Chefe")
    assert created is False
    assert user.id == winner.id


# ---------- create_initial_admin (lê o .env) ----------
@pytest.fixture
def session_is_the_test_db(db, monkeypatch):
    """Faz o bootstrap usar a sessão de teste (com rollback) sem fechá-la."""

    @contextmanager
    def fake_session_local():
        yield db

    monkeypatch.setattr(bootstrap, "SessionLocal", fake_session_local)
    return db


def _configure(monkeypatch, email, password, name="Administrador"):
    monkeypatch.setattr(settings, "admin_email", email)
    monkeypatch.setattr(settings, "admin_password", password)
    monkeypatch.setattr(settings, "admin_name", name)


def test_nothing_configured_does_nothing(monkeypatch):
    _configure(monkeypatch, None, None)

    def must_not_open_a_session():
        raise AssertionError("não deveria abrir sessão")

    monkeypatch.setattr(bootstrap, "SessionLocal", must_not_open_a_session)
    bootstrap.create_initial_admin()


@pytest.mark.parametrize(("email", "password"), [(EMAIL, None), (None, PASSWORD)])
def test_only_one_of_the_two_is_a_configuration_error(monkeypatch, email, password):
    _configure(monkeypatch, email, password)
    with pytest.raises(RuntimeError, match="ADMIN_EMAIL e ADMIN_PASSWORD juntos"):
        bootstrap.create_initial_admin()


def test_invalid_config_fails_loudly_without_leaking_the_password(monkeypatch, session_is_the_test_db):
    _configure(monkeypatch, EMAIL, "curta")
    with pytest.raises(RuntimeError) as error:
        bootstrap.create_initial_admin()
    assert "password" in str(error.value)
    assert "curta" not in str(error.value)


def test_blank_env_values_count_as_unset():
    from app.core.config import Settings

    s = Settings(database_url="postgresql://x", secret_key="k", admin_email="  ", admin_password="")
    assert s.admin_email is None and s.admin_password is None


def test_creates_and_is_safe_to_run_on_every_boot(monkeypatch, session_is_the_test_db):
    db = session_is_the_test_db
    _configure(monkeypatch, EMAIL, PASSWORD, "Chefe")
    bootstrap.create_initial_admin()
    bootstrap.create_initial_admin()
    bootstrap.create_initial_admin()
    assert _count(db) == 1


def test_logs_a_warning_when_the_email_belongs_to_a_non_admin(monkeypatch, session_is_the_test_db, caplog):
    # o fileConfig do alembic/env.py (rodado pela fixture do banco) desativa loggers já existentes
    monkeypatch.setattr(bootstrap.logger, "disabled", False)
    monkeypatch.setattr(bootstrap.logger, "propagate", True)
    make_user(session_is_the_test_db, email=EMAIL, status=AccountStatus.ATIVADA)
    _configure(monkeypatch, EMAIL, PASSWORD)
    with caplog.at_level("WARNING", logger="uvicorn.error"):
        bootstrap.create_initial_admin()
    assert "NÃO é administradora" in caplog.text
    assert PASSWORD not in caplog.text


# ---------- ponta a ponta: subir o servidor e logar com o admin ----------
def test_server_startup_creates_an_admin_who_can_log_in(monkeypatch, session_is_the_test_db):
    db = session_is_the_test_db
    _configure(monkeypatch, EMAIL, PASSWORD, "Chefe")

    def override():
        yield db

    app.dependency_overrides[get_db] = override
    try:
        with TestClient(app) as client:  # entrar no "with" dispara o lifespan (a subida)
            token = client.post("/auth/token", data={"username": EMAIL, "password": PASSWORD})
            assert token.status_code == 200
            me = client.get("/users/me", headers={"Authorization": f"Bearer {token.json()['access_token']}"})
            assert me.json()["permission"] == "administrador"
    finally:
        app.dependency_overrides.clear()
