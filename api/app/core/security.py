import hashlib
import secrets
from datetime import UTC, datetime, timedelta

import jwt
from pwdlib import PasswordHash

from app.core.config import settings
from app.core.exceptions import InvalidTokenError

password_hasher = PasswordHash.recommended()

def hash_password(password) -> str:
    return password_hasher.hash(password)

def verify_password(password, hashed) -> bool:
    return password_hasher.verify(password, hashed)

def create_access_token(user_id) -> str:
    return jwt.encode(
        payload={
            "sub": str(user_id),
            "exp": datetime.now(UTC) + timedelta(minutes=settings.access_token_expire_minutes),
            "iat": datetime.now(UTC)
        },
        key=settings.secret_key,
        algorithm=settings.algorithm
    )

def new_link_token() -> tuple[str, str]:
    """Token aleatório para links de e-mail. Devolve (token_para_o_link, hash_para_o_banco)."""
    token = secrets.token_urlsafe(32)
    return token, hash_link_token(token)


def hash_link_token(token: str) -> str:
    return hashlib.sha256(token.encode()).hexdigest()


def decode_access_token_claims(token) -> tuple[int, int]:
    """Devolve (id do usuário, instante de emissão em segundos)."""
    try:
        payload = jwt.decode(
            jwt=token,
            key=settings.secret_key,
            algorithms=[settings.algorithm],
            options={"require": ["exp", "iat", "sub"]},
        )
        return int(payload["sub"]), int(payload["iat"])
    except (jwt.InvalidTokenError, ValueError) as exc:
        raise InvalidTokenError("Token inválido ou expirado") from exc


def decode_access_token(token) -> int:
    try:
        payload = jwt.decode(
            jwt=token,
            key=settings.secret_key,
            algorithms=[settings.algorithm],
            options={"require": ["exp", "iat", "sub"]},
        )
        return int(payload["sub"])
    except(jwt.InvalidTokenError, ValueError) as exc:
        raise InvalidTokenError("Token inválido ou expirado") from exc