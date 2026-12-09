from datetime import UTC, datetime

import pytest
from sqlalchemy import select, text
from sqlalchemy.exc import IntegrityError

from app.core.exceptions import EmailAlreadyRegisteredError, InvalidCredentialsError
from app.core.security import hash_password, verify_password
from app.models import AccountStatus, PermissionType, User
from app.schemas import UserCreate
from app.services import auth as auth_service
from app.services.auth import authenticate, register_user
from tests.factories import make_user

PASSWORD = "senha-segura-123"


def new_user_data(**overrides) -> UserCreate:
    data = {"name": "Ana Souza", "email": "ana@example.com", "password": PASSWORD}
    data.update(overrides)
    return UserCreate(**data)


# ---------- register_user ----------


def test_register_user_creates_an_active_common_user(db):
    user = register_user(db, new_user_data())

    assert user.id is not None
    assert user.name == "Ana Souza"
    assert user.email == "ana@example.com"
    assert user.status == AccountStatus.ATIVADA
    assert user.permission == PermissionType.COMUM


def test_register_user_never_stores_the_plain_password(db):
    user = register_user(db, new_user_data())

    assert user.password_hash != PASSWORD
    assert user.password_hash.startswith("$argon2")
    assert verify_password(PASSWORD, user.password_hash)


def test_register_user_stores_birth_date(db):
    user = register_user(db, new_user_data(birth_date="2000-05-10"))

    assert str(user.birth_date) == "2000-05-10"


def test_register_user_persists_in_the_database(db):
    user = register_user(db, new_user_data())

    found = db.scalar(select(User).where(User.email == "ana@example.com"))

    assert found is not None
    assert found.id == user.id


def test_register_user_rejects_duplicate_email(db):
    register_user(db, new_user_data())

    with pytest.raises(EmailAlreadyRegisteredError):
        register_user(db, new_user_data(name="Outra Ana"))


def test_register_user_treats_email_case_as_the_same_account(db):
    register_user(db, new_user_data(email="ana@example.com"))

    with pytest.raises(EmailAlreadyRegisteredError):
        register_user(db, new_user_data(email="ANA@Example.COM"))


def test_register_user_race_condition_is_caught_by_the_database(db, monkeypatch):
    """Duas requisições simultâneas passam da checagem inicial; a constraint do banco barra."""
    register_user(db, new_user_data())
    monkeypatch.setattr(db, "scalar", lambda *args, **kwargs: None)  # checagem "não acha ninguém"

    with pytest.raises(EmailAlreadyRegisteredError):
        register_user(db, new_user_data(name="Outra Ana"))

    monkeypatch.undo()
    # o savepoint isolou o erro: a sessão continua utilizável
    assert db.execute(text("SELECT 1")).scalar() == 1


def test_register_user_does_not_hide_other_integrity_errors(db):
    """Só a duplicidade de e-mail vira EmailAlreadyRegisteredError; o resto deve aparecer."""
    broken = UserCreate.model_construct(
        name=None, email="x@example.com", password=PASSWORD, birth_date=None
    )

    with pytest.raises(IntegrityError):
        register_user(db, broken)


# ---------- authenticate ----------


def test_authenticate_returns_the_user_with_correct_credentials(db):
    registered = register_user(db, new_user_data())
    registered.email_verified_at = datetime.now(UTC)

    user = authenticate(db, "ana@example.com", PASSWORD)

    assert user.id == registered.id


def test_authenticate_is_case_and_whitespace_insensitive_for_email(db):
    registered = register_user(db, new_user_data())
    registered.email_verified_at = datetime.now(UTC)

    user = authenticate(db, "  ANA@Example.COM ", PASSWORD)

    assert user.id == registered.id


def test_authenticate_rejects_wrong_password(db):
    register_user(db, new_user_data())

    with pytest.raises(InvalidCredentialsError):
        authenticate(db, "ana@example.com", "senha-errada-123")


def test_authenticate_rejects_unknown_email(db):
    with pytest.raises(InvalidCredentialsError):
        authenticate(db, "ninguem@example.com", PASSWORD)


@pytest.mark.parametrize("status", [AccountStatus.DESATIVADA, AccountStatus.EXCLUIDA])
def test_authenticate_rejects_inactive_accounts_even_with_correct_password(db, status):
    make_user(
        db,
        email="inativa@example.com",
        password_hash=hash_password(PASSWORD),
        status=status,
    )

    with pytest.raises(InvalidCredentialsError):
        authenticate(db, "inativa@example.com", PASSWORD)


def test_unknown_email_and_wrong_password_give_the_same_error(db):
    """A resposta não pode revelar se o e-mail existe."""
    register_user(db, new_user_data())

    with pytest.raises(InvalidCredentialsError) as wrong_password:
        authenticate(db, "ana@example.com", "senha-errada-123")
    with pytest.raises(InvalidCredentialsError) as unknown_email:
        authenticate(db, "ninguem@example.com", "senha-errada-123")

    assert type(wrong_password.value) is type(unknown_email.value)
    assert str(wrong_password.value) == str(unknown_email.value)


def test_unknown_email_still_runs_a_password_check(db, monkeypatch):
    """Para o tempo de resposta não revelar que a conta não existe."""
    calls = []
    real_verify = auth_service.verify_password

    def spy(password, hashed):
        calls.append(hashed)
        return real_verify(password, hashed)

    monkeypatch.setattr(auth_service, "verify_password", spy)

    with pytest.raises(InvalidCredentialsError):
        authenticate(db, "ninguem@example.com", PASSWORD)

    assert len(calls) == 1


def test_errors_do_not_leak_the_password(db):
    register_user(db, new_user_data())

    with pytest.raises(InvalidCredentialsError) as error:
        authenticate(db, "ana@example.com", "minha-senha-secreta")

    assert "minha-senha-secreta" not in str(error.value)
    assert "minha-senha-secreta" not in repr(error.value)
