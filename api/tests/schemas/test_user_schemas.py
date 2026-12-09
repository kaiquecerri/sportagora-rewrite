from datetime import UTC, date, datetime, timedelta

import pytest
from pydantic import ValidationError

from app.models import PermissionType, User
from app.schemas.user import UserCreate, UserRead
from tests.factories import make_user

VALID = {
    "name": "Ana Souza",
    "email": "ana@example.com",
    "password": "senha-segura-123",
}


def build(**overrides) -> UserCreate:
    return UserCreate(**{**VALID, **overrides})


def errors_for(**overrides) -> list[tuple[str, str]]:
    """Devolve [(campo, tipo_do_erro)] de uma entrada inválida."""
    with pytest.raises(ValidationError) as error:
        build(**overrides)
    return [(e["loc"][0], e["type"]) for e in error.value.errors()]


# ---------- UserCreate: caso válido ----------


def test_valid_user_is_accepted():
    user = build()

    assert user.name == "Ana Souza"
    assert user.email == "ana@example.com"
    assert user.password == "senha-segura-123"
    assert user.birth_date is None


# ---------- UserCreate: e-mail ----------


def test_email_is_normalized_to_lowercase_and_trimmed():
    assert build(email="  Ana@Example.COM ").email == "ana@example.com"


@pytest.mark.parametrize(
    "invalid_email",
    ["", "abc", "ana@", "@example.com", "ana@@example.com", "ana souza@example.com"],
)
def test_invalid_email_is_rejected(invalid_email):
    assert ("email", "value_error") in errors_for(email=invalid_email)


# ---------- UserCreate: senha ----------


@pytest.mark.parametrize("length", [8, 64, 128])
def test_password_with_allowed_length_is_accepted(length):
    assert len(build(password="a" * length).password) == length


@pytest.mark.parametrize(
    ("length", "error_type"),
    [(0, "string_too_short"), (7, "string_too_short"), (129, "string_too_long")],
)
def test_password_with_invalid_length_is_rejected(length, error_type):
    assert ("password", error_type) in errors_for(password="a" * length)


def test_password_is_not_trimmed():
    # espaços fazem parte da senha: não podem ser removidos em silêncio
    assert build(password="  senha com espaços  ").password == "  senha com espaços  "


# ---------- UserCreate: nome ----------


def test_name_is_trimmed():
    assert build(name="  Ana  ").name == "Ana"


@pytest.mark.parametrize("name", ["", "  ", "Al"])
def test_name_too_short_is_rejected(name):
    assert ("name", "string_too_short") in errors_for(name=name)


def test_name_with_exactly_60_characters_is_accepted():
    assert len(build(name="a" * 60).name) == 60


def test_name_with_61_characters_is_rejected():
    assert ("name", "string_too_long") in errors_for(name="a" * 61)


# ---------- UserCreate: data de nascimento ----------


def test_birth_date_is_optional():
    assert build(birth_date=None).birth_date is None


def test_birth_date_accepts_iso_string():
    assert build(birth_date="2000-05-10").birth_date == date(2000, 5, 10)


def test_birth_date_today_is_accepted():
    assert build(birth_date=date.today()).birth_date == date.today()


def test_birth_date_in_the_future_is_rejected():
    tomorrow = date.today() + timedelta(days=1)

    assert ("birth_date", "value_error") in errors_for(birth_date=tomorrow)


def test_birth_date_with_invalid_format_is_rejected():
    assert errors_for(birth_date="10/05/2000")[0][0] == "birth_date"


# ---------- UserCreate: campos obrigatórios e extras ----------


@pytest.mark.parametrize("missing", ["name", "email", "password"])
def test_required_fields(missing):
    data = {k: v for k, v in VALID.items() if k != missing}

    with pytest.raises(ValidationError) as error:
        UserCreate(**data)

    assert (missing, "missing") in [(e["loc"][0], e["type"]) for e in error.value.errors()]


@pytest.mark.parametrize(
    ("field", "value"),
    [
        ("permission", "administrador"),
        ("status", "ativada"),
        ("id", 1),
        ("password_hash", "x"),
    ],
)
def test_extra_fields_are_forbidden(field, value):
    """Garante que ninguém se cadastra como administrador mandando campos a mais."""
    assert (field, "extra_forbidden") in errors_for(**{field: value})


# ---------- UserRead ----------


def test_user_read_never_exposes_password_fields():
    assert "password_hash" not in UserRead.model_fields
    assert "password" not in UserRead.model_fields


def test_user_read_has_exactly_the_public_fields():
    assert set(UserRead.model_fields) == {
        "id",
        "name",
        "email",
        "permission",
        "icon",
        "banner",
        "birth_date",
        "created_at",
    }


def test_user_read_is_built_from_a_database_user(db):
    user = make_user(db, name="Ana Souza", email="ana@example.com")
    db.refresh(user)

    read = UserRead.model_validate(user)

    assert read.id == user.id
    assert read.name == "Ana Souza"
    assert read.email == "ana@example.com"
    assert read.permission == PermissionType.COMUM
    assert read.created_at == user.created_at


def test_user_read_dump_does_not_leak_the_hash(db):
    user = make_user(db, password_hash="$argon2id$segredo")
    db.refresh(user)

    dumped = UserRead.model_validate(user).model_dump(mode="json")

    assert "password_hash" not in dumped
    assert "segredo" not in str(dumped)
    assert dumped["permission"] == "comum"
    assert isinstance(dumped["created_at"], str)


def test_user_read_does_not_revalidate_stored_names():
    """Dado já gravado no banco não pode quebrar a resposta se a regra de entrada mudar."""
    stored = User(
        id=1,
        name="Li",  # mais curto que o mínimo aceito hoje no cadastro
        email="ana@example.com",
        password_hash="x",
        permission=PermissionType.COMUM,
        created_at=datetime.now(UTC),
    )

    assert UserRead.model_validate(stored).name == "Li"


def test_user_read_does_not_revalidate_stored_emails():
    stored = User(
        id=1,
        name="Ana Souza",
        email="legado@servidor.local",  # domínio que o EmailStr rejeita
        password_hash="x",
        permission=PermissionType.COMUM,
        created_at=datetime.now(UTC),
    )

    assert UserRead.model_validate(stored).email == "legado@servidor.local"
