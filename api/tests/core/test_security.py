from datetime import UTC, datetime, timedelta

import jwt
import pytest

from app.core.config import settings
from app.core.exceptions import AppError, InvalidTokenError
from app.core.security import (
    create_access_token,
    decode_access_token,
    hash_password,
    verify_password,
)

OTHER_KEY = "x" * 64  # chave diferente da do app (longa, para não gerar aviso do PyJWT)


def _raw_payload(token: str) -> dict:
    """Lê o payload sem validar nada (só para inspecionar os claims)."""
    return jwt.decode(
        token,
        settings.secret_key,
        algorithms=[settings.algorithm],
        options={"verify_exp": False, "verify_iat": False},
    )


def _signed_token(payload: dict, key: str | None = None, algorithm: str | None = None) -> str:
    return jwt.encode(
        payload,
        key if key is not None else settings.secret_key,
        algorithm=algorithm or settings.algorithm,
    )


def _valid_payload(**overrides) -> dict:
    now = datetime.now(UTC)
    payload = {"sub": "1", "iat": now, "exp": now + timedelta(minutes=30)}
    payload.update(overrides)
    return payload


# ---------- hash de senha ----------


def test_hash_is_not_the_plain_password():
    hashed = hash_password("senha-segura-123")

    assert hashed != "senha-segura-123"
    assert hashed.startswith("$argon2")


def test_verify_password_accepts_correct_password():
    hashed = hash_password("senha-segura-123")

    assert verify_password("senha-segura-123", hashed) is True


def test_verify_password_rejects_wrong_password():
    hashed = hash_password("senha-segura-123")

    assert verify_password("outra-senha", hashed) is False


def test_same_password_generates_different_hashes():
    # cada hash usa um "salt" aleatório
    assert hash_password("senha-segura-123") != hash_password("senha-segura-123")


# ---------- criação e leitura do token ----------


def test_token_roundtrip_returns_the_same_user_id():
    token = create_access_token(42)

    assert decode_access_token(token) == 42


def test_new_token_is_not_already_expired():
    """Pega o bug do datetime.now() sem fuso: o token nascia vencido no Brasil (UTC-3)."""
    token = create_access_token(1)

    exp = _raw_payload(token)["exp"]

    assert exp > datetime.now(UTC).timestamp()


def test_token_lifetime_matches_the_setting():
    token = create_access_token(1)

    payload = _raw_payload(token)

    assert payload["exp"] - payload["iat"] == settings.access_token_expire_minutes * 60


def test_token_payload_only_has_sub_exp_and_iat():
    """Protege contra alguém colocar dado sensível no token sem querer."""
    token = create_access_token(42)

    payload = _raw_payload(token)

    assert set(payload) == {"sub", "exp", "iat"}
    assert payload["sub"] == "42"  # string, como exige o JWT


# ---------- tokens que devem ser rejeitados ----------


def test_expired_token_is_rejected(monkeypatch):
    monkeypatch.setattr(settings, "access_token_expire_minutes", -1)
    token = create_access_token(1)

    with pytest.raises(InvalidTokenError):
        decode_access_token(token)


def test_tampered_signature_is_rejected():
    header, payload, signature = create_access_token(1).split(".")
    # troca o 1º caractere da assinatura (ele carrega 6 bits "de verdade")
    tampered_signature = ("A" if signature[0] != "A" else "B") + signature[1:]
    tampered = f"{header}.{payload}.{tampered_signature}"

    with pytest.raises(InvalidTokenError):
        decode_access_token(tampered)


def test_token_signed_with_another_key_is_rejected():
    token = _signed_token(_valid_payload(), key=OTHER_KEY)

    with pytest.raises(InvalidTokenError):
        decode_access_token(token)


def test_token_with_algorithm_none_is_rejected():
    """Ataque clássico: token sem assinatura. O decode só aceita o algoritmo configurado."""
    token = jwt.encode(_valid_payload(), key=None, algorithm="none")

    with pytest.raises(InvalidTokenError):
        decode_access_token(token)


@pytest.mark.parametrize("missing", ["exp", "iat", "sub"])
def test_token_missing_a_required_claim_is_rejected(missing):
    payload = _valid_payload()
    del payload[missing]
    token = _signed_token(payload)

    with pytest.raises(InvalidTokenError):
        decode_access_token(token)


def test_token_with_non_numeric_subject_is_rejected():
    token = _signed_token(_valid_payload(sub="abc"))

    with pytest.raises(InvalidTokenError):
        decode_access_token(token)


@pytest.mark.parametrize("garbage", ["", "abc", "a.b.c", "Bearer xyz", "...."])
def test_malformed_token_is_rejected(garbage):
    with pytest.raises(InvalidTokenError):
        decode_access_token(garbage)


# ---------- exceções ----------


def test_invalid_token_error_is_an_app_error():
    assert issubclass(InvalidTokenError, AppError)


def test_decode_does_not_leak_pyjwt_exceptions():
    """Quem chama o decode só precisa conhecer a exceção do app, nunca a do PyJWT."""
    with pytest.raises(InvalidTokenError) as error:
        decode_access_token("lixo")

    assert not isinstance(error.value, jwt.InvalidTokenError)
