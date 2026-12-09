"""Limites de tentativas (força bruta e abuso), guardados no Postgres.

Ficam no banco, e não na memória, porque a API roda com vários workers (e vários containers):
um contador em memória deixaria o atacante tentar de novo a cada worker.

Cada função usa um único INSERT ... ON CONFLICT: o contador é atômico mesmo com requisições
simultâneas. `register_failure` e `hit` dão commit na hora, porque os erros contados não podem ser desfeitos
quando a requisição termina em 4xx. Chame-os antes de mexer em qualquer outra coisa.
"""
import hashlib
from datetime import UTC, datetime, timedelta

from sqlalchemy import delete, select, text
from sqlalchemy.orm import Session

from app.core.config import settings
from app.core.exceptions import TooManyAttemptsError
from app.models import RateLimit


def is_exempt(ip: str) -> bool:
    """IP na lista THROTTLE_EXEMPT_IPS (uso temporário em testes)."""
    allowed = {x.strip() for x in settings.throttle_exempt_ips.split(",") if x.strip()}
    return ip in allowed


def key_for(*parts: str) -> str:
    """Monta a chave. Valores livres (e-mail, IP) viram hash: tamanho fixo e nada de dado pessoal no banco."""
    head, *rest = parts
    return head + ":" + hashlib.sha256("|".join(rest).lower().encode()).hexdigest()[:40]


def retry_after(db: Session, key: str) -> int:
    """Segundos até a chave ser liberada (0 = livre)."""
    blocked_until = db.scalar(select(RateLimit.blocked_until).where(RateLimit.key == key))
    if blocked_until is None:
        return 0
    return max(0, int((blocked_until - datetime.now(UTC)).total_seconds()) + 1)


def ensure_not_blocked(db: Session, *keys: str) -> None:
    waits = [retry_after(db, k) for k in keys]
    if any(waits):
        raise TooManyAttemptsError(max(waits))


def register_failure(db: Session, key: str, *, max_attempts: int, window: timedelta, block_for: timedelta) -> bool:
    """Conta uma falha. Devolve True se esta falha fez a chave ser bloqueada."""
    now = datetime.now(UTC)
    row = db.execute(
        text("""
            INSERT INTO rate_limits AS r (key, count, window_start, blocked_until)
            VALUES (:key, 1, :now, NULL)
            ON CONFLICT (key) DO UPDATE SET
                count = CASE WHEN r.window_start < :now - :window THEN 1 ELSE r.count + 1 END,
                window_start = CASE WHEN r.window_start < :now - :window THEN :now ELSE r.window_start END,
                blocked_until = CASE
                    WHEN (CASE WHEN r.window_start < :now - :window THEN 1 ELSE r.count + 1 END) >= :max
                    THEN :now + :block ELSE r.blocked_until END
            RETURNING count, blocked_until
        """),
        {"key": key, "now": now, "window": window, "max": max_attempts, "block": block_for},
    ).one()
    db.commit()  # o contador precisa sobreviver ao erro 4xx que vem a seguir
    return row.count >= max_attempts


def hit(db: Session, key: str, *, limit: int, window: timedelta) -> None:
    """Limite simples: no máximo `limit` chamadas por janela; passou disso, TooManyAttemptsError."""
    now = datetime.now(UTC)
    row = db.execute(
        text("""
            INSERT INTO rate_limits AS r (key, count, window_start)
            VALUES (:key, 1, :now)
            ON CONFLICT (key) DO UPDATE SET
                count = CASE WHEN r.window_start < :now - :window THEN 1 ELSE r.count + 1 END,
                window_start = CASE WHEN r.window_start < :now - :window THEN :now ELSE r.window_start END
            RETURNING count, window_start
        """),
        {"key": key, "now": now, "window": window},
    ).one()
    db.commit()  # idem: o contador não pode ser desfeito junto com a requisição
    if row.count > limit:
        wait = int((row.window_start + window - now).total_seconds()) + 1
        raise TooManyAttemptsError(max(wait, 1))


def clear(db: Session, key: str) -> None:
    db.execute(delete(RateLimit).where(RateLimit.key == key))


def purge_expired(db: Session) -> int:
    """Apaga contadores antigos (rodado na subida da API)."""
    cutoff = datetime.now(UTC) - timedelta(days=2)
    result = db.execute(
        delete(RateLimit).where(
            RateLimit.window_start < cutoff,
            (RateLimit.blocked_until.is_(None)) | (RateLimit.blocked_until < datetime.now(UTC)),
        )
    )
    return result.rowcount
