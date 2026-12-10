"""Configuração global dos testes.

Os testes NUNCA usam o banco de desenvolvimento: usam `<nome>_test`, criado
automaticamente, recriado do zero a cada execução do pytest e preenchido pelas
migrations do Alembic (o que também testa as migrations).
"""
from pathlib import Path

import pytest
from sqlalchemy import create_engine, text
from sqlalchemy.engine import make_url
from sqlalchemy.orm import Session

# --- 1) Aponta o app para o banco de teste ANTES de importar qualquer coisa do banco ---
from app.core.config import settings

_dev_url = make_url(settings.database_url)
_TEST_DB_NAME = (
    _dev_url.database
    if _dev_url.database.endswith("_test")
    else f"{_dev_url.database}_test"
)
_test_url = _dev_url.set(database=_TEST_DB_NAME)
settings.database_url = _test_url.render_as_string(hide_password=False)
# O admin inicial do seu .env não deve ser criado no banco de teste (os testes que
# precisam dele configuram isso sozinhos).
settings.admin_email = None
settings.admin_password = None
# e-mails dos testes ficam em memória (app.services.mailer.outbox)
settings.mail_backend = "memory"
settings.cookie_api_prefix = ""
# o trabalhador de segundo plano não roda nos testes (eles chamam as funções direto)
settings.notification_interval_seconds = 0

# --- 2) Agora é seguro importar o resto (engine, modelos, app) ---
from alembic.config import Config
from fastapi.testclient import TestClient

from alembic import command
from app.db.session import engine, get_db
from app.main import app

API_DIR = Path(__file__).resolve().parents[1]


def _assert_is_test_database() -> None:
    """Trava de segurança: nunca apagar nada em um banco que não seja de teste."""
    database = engine.url.database
    assert database and database.endswith("_test"), (
        f"Recusando rodar os testes no banco {database!r}: o nome deve terminar com _test"
    )


def _create_test_database_if_missing() -> None:
    """Conecta no banco 'postgres' (administrativo) e cria o banco de teste se não existir."""
    admin_engine = create_engine(
        _test_url.set(database="postgres"), isolation_level="AUTOCOMMIT"
    )
    try:
        with admin_engine.connect() as conn:
            exists = conn.execute(
                text("SELECT 1 FROM pg_database WHERE datname = :name"),
                {"name": _TEST_DB_NAME},
            ).scalar()
            if not exists:
                conn.execute(text(f'CREATE DATABASE "{_TEST_DB_NAME}"'))
    finally:
        admin_engine.dispose()


@pytest.fixture(scope="session", autouse=True)
def database():
    """Cria o banco de teste, zera o schema e aplica todas as migrations."""
    _assert_is_test_database()
    _create_test_database_if_missing()

    with engine.begin() as conn:
        conn.execute(text("DROP SCHEMA public CASCADE"))
        conn.execute(text("CREATE SCHEMA public"))

    alembic_config = Config(str(API_DIR / "alembic.ini"))
    command.upgrade(alembic_config, "head")

    yield

    engine.dispose()


@pytest.fixture
def db(database) -> Session:
    """Sessão isolada: tudo o que o teste fizer sofre rollback no final."""
    connection = engine.connect()
    transaction = connection.begin()
    session = Session(bind=connection, join_transaction_mode="create_savepoint")

    yield session

    session.close()
    transaction.rollback()
    connection.close()


@pytest.fixture
def client(db: Session):
    """Cliente HTTP da API usando a sessão de teste (com rollback)."""

    def override_get_db():
        yield db

    app.dependency_overrides[get_db] = override_get_db
    with TestClient(app) as test_client:
        yield test_client
    app.dependency_overrides.clear()


@pytest.fixture
def uploads(tmp_path, monkeypatch):
    """Pasta de uploads isolada (descartada ao fim do teste)."""
    monkeypatch.setattr(settings, "upload_dir", str(tmp_path))
    return tmp_path
