"""Web push: inscrições e envio das notificações do site para o aparelho."""
import json
import logging
from datetime import timedelta

from sqlalchemy import delete, select
from sqlalchemy.orm import Session

from app.core.config import settings
from app.models import Notification, PushSubscription

logger = logging.getLogger(__name__)
MAX_PER_USER = 10
RECENT = timedelta(hours=1)  # notificação mais velha que isso não vira push (evita enxurrada após downtime)


def enabled() -> bool:
    return bool(settings.vapid_public_key and settings.vapid_private_key)


def subscribe(db: Session, user_id: int, endpoint: str, p256dh: str, auth: str) -> None:
    existing = db.scalar(select(PushSubscription).where(PushSubscription.endpoint == endpoint))
    if existing:
        existing.user_id, existing.p256dh, existing.auth = user_id, p256dh, auth
    else:
        db.add(PushSubscription(user_id=user_id, endpoint=endpoint, p256dh=p256dh, auth=auth))
    db.flush()
    ids = list(db.scalars(select(PushSubscription.id).where(PushSubscription.user_id == user_id).order_by(PushSubscription.id.desc())))
    if len(ids) > MAX_PER_USER:  # mantém só os aparelhos mais recentes
        db.execute(delete(PushSubscription).where(PushSubscription.id.in_(ids[MAX_PER_USER:])))


def unsubscribe(db: Session, user_id: int, endpoint: str) -> None:
    db.execute(delete(PushSubscription).where(PushSubscription.user_id == user_id, PushSubscription.endpoint == endpoint))


def _send(sub: PushSubscription, payload: dict) -> bool | None:
    """True = enviou; False = inscrição morta (apagar); None = falha temporária."""
    from pywebpush import WebPushException, webpush

    try:
        webpush(
            subscription_info={"endpoint": sub.endpoint, "keys": {"p256dh": sub.p256dh, "auth": sub.auth}},
            data=json.dumps(payload),
            vapid_private_key=settings.vapid_private_key,
            vapid_claims={"sub": settings.vapid_subject},
            ttl=3600,
            timeout=10,
        )
        return True
    except WebPushException as exc:
        status = getattr(exc.response, "status_code", None)
        if status in (404, 410):
            return False
        logger.warning("Falha no push: %s", exc)
        return None
    except Exception:
        logger.exception("Erro inesperado no push")
        return None


def run_push(db: Session, now, batch: int = 50) -> int:
    """Envia por push as notificações novas. Marca como enviada mesmo sem inscrição (push é só um extra)."""
    if not enabled():
        return 0
    rows = db.scalars(
        select(Notification)
        .where(Notification.pushed_at.is_(None), Notification.created_at > now - RECENT)
        .order_by(Notification.id)
        .limit(batch)
        .with_for_update(skip_locked=True)
    ).all()
    for n in rows:
        subs = list(db.scalars(select(PushSubscription).where(PushSubscription.user_id == n.user_id)))
        payload = {"title": n.title, "body": n.body, "url": n.link or "/"}
        for sub in subs:
            if _send(sub, payload) is False:
                db.delete(sub)
        n.pushed_at = now
    db.flush()
    return len(rows)
