"""Cookies da sessão: o token nunca fica ao alcance do JavaScript da página.

- sa_access  (httpOnly): JWT curto, enviado em toda requisição
- sa_refresh (httpOnly): renovação; só viaja para /auth (refresh e logout)
- sa_csrf    (legível): valor que o front devolve no cabeçalho X-CSRF-Token (proteção CSRF) e que
                        também avisa ao front que existe sessão
"""
import secrets

from fastapi import Response

from app.core.config import settings
from app.core.security import create_access_token
from app.models import User

ACCESS = "sa_access"
REFRESH = "sa_refresh"
CSRF = "sa_csrf"


def _set(response: Response, key: str, value: str, max_age: int, *, http_only: bool, path: str = "/") -> None:
    response.set_cookie(
        key, value, max_age=max_age, path=path, httponly=http_only, secure=settings.cookie_secure, samesite="lax"
    )


def set_session(response: Response, user: User, refresh_raw: str) -> str:
    """Grava os três cookies. Devolve o access token (também vai no corpo, para clientes de API)."""
    access = create_access_token(user.id)
    refresh_age = settings.refresh_token_expire_days * 86400
    _set(response, ACCESS, access, settings.access_token_expire_minutes * 60, http_only=True)
    _set(response, REFRESH, refresh_raw, refresh_age, http_only=True, path=f"{settings.cookie_api_prefix}/auth")
    _set(response, CSRF, secrets.token_urlsafe(24), refresh_age, http_only=False)
    return access


def clear_session(response: Response) -> None:
    response.delete_cookie(ACCESS, path="/")
    response.delete_cookie(REFRESH, path=f"{settings.cookie_api_prefix}/auth")
    response.delete_cookie(CSRF, path="/")
