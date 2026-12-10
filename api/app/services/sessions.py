"""Refresh tokens: sessão longa que se renova sozinha, com rotação e detecção de reuso.

O navegador guarda o refresh token num cookie httpOnly. Cada renovação invalida o token usado e
entrega um novo. Se um token JÁ USADO aparecer de novo (alguém copiou o cookie), a família inteira
é revogada e a pessoa precisa entrar de novo.
"""
import secrets
from datetime import UTC, datetime, timedelta

from sqlalchemy import delete, select, update
from sqlalchemy.orm import Session

from app.core.config import settings
from app.core.exceptions import InvalidTokenError
from app.core.security import hash_link_token
from app.models import AccountStatus, RefreshToken, User

# duas abas renovando ao mesmo tempo usam o mesmo token: dentro desta janela não é tratado como roubo
REUSE_GRACE = timedelta(seconds=15)


def _now() -> datetime:
    return datetime.now(UTC)


def issue(db: Session, user: User, family_id: str | None = None) -> str:
    """Cria um refresh token novo e devolve o valor que vai para o cookie."""
    now = _now()
    db.execute(delete(RefreshToken).where(RefreshToken.user_id == user.id, RefreshToken.expires_at < now))
    raw = secrets.token_urlsafe(48)
    db.add(
        RefreshToken(
            user_id=user.id,
            token_hash=hash_link_token(raw),
            family_id=family_id or secrets.token_hex(16),
            expires_at=now + timedelta(days=settings.refresh_token_expire_days),
        )
    )
    db.flush()
    return raw


def rotate(db: Session, raw: str) -> tuple[User, str]:
    """Troca um refresh token válido por outro. Devolve (usuário, novo valor do cookie)."""
    row = db.scalar(select(RefreshToken).where(RefreshToken.token_hash == hash_link_token(raw)).with_for_update())
    now = _now()
    if row is None or row.expires_at <= now:
        raise InvalidTokenError("Sessão expirada")
    if row.revoked_at is not None:
        if now - row.revoked_at > REUSE_GRACE:  # reuso fora da janela: trata como roubo
            revoke_family(db, row.family_id)
        raise InvalidTokenError("Sessão expirada")
    user = db.get(User, row.user_id)
    if (
        user is None
        or user.status is not AccountStatus.ATIVADA
        or user.email_verified_at is None
        or (user.password_changed_at is not None and row.created_at < user.password_changed_at)
    ):
        revoke_family(db, row.family_id)
        raise InvalidTokenError("Sessão expirada")
    row.revoked_at = now
    return user, issue(db, user, row.family_id)


def revoke_family(db: Session, family_id: str) -> None:
    db.execute(
        update(RefreshToken)
        .where(RefreshToken.family_id == family_id, RefreshToken.revoked_at.is_(None))
        .values(revoked_at=_now())
    )
    db.flush()


def revoke(db: Session, raw: str | None) -> None:
    """Encerra a sessão deste refresh token (logout)."""
    if not raw:
        return
    row = db.scalar(select(RefreshToken).where(RefreshToken.token_hash == hash_link_token(raw)))
    if row is not None:
        revoke_family(db, row.family_id)
