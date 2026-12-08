import pytest
from pydantic import ValidationError

from app.schemas.auth import Token


def test_token_type_defaults_to_bearer():
    token = Token(access_token="abc.def.ghi")

    assert token.access_token == "abc.def.ghi"
    assert token.token_type == "bearer"


def test_token_requires_access_token():
    with pytest.raises(ValidationError):
        Token()


def test_token_serializes_to_the_oauth2_format():
    assert Token(access_token="abc").model_dump() == {
        "access_token": "abc",
        "token_type": "bearer",
    }
