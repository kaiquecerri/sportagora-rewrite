"""Notificações no site + e-mail (caixa de saída) + lembretes de evento."""
import logging
from datetime import UTC, datetime, timedelta

from sqlalchemy import func, select, update
from sqlalchemy.orm import Session

from app.core.config import settings
from app.models import AccountStatus, Event, Notification, Registration, Ticket, User
from app.services import email_templates as tpl
from app.services.mailer import send_email

logger = logging.getLogger(__name__)


def _now() -> datetime:
    return datetime.now(UTC)


def notify(db: Session, user_id: int, title: str, body: str, link: str | None = None, email: bool = True) -> None:
    db.add(Notification(user_id=user_id, title=title[:120], body=body[:400], link=link, send_email=email))
    db.flush()


def notify_event_registrants(db: Session, event: Event, title: str, body: str, exclude_user_id: int | None = None) -> int:
    ids = set(
        db.scalars(
            select(Registration.user_id)
            .join(Ticket, Registration.ticket_id == Ticket.id)
            .where(Ticket.event_id == event.id)
        )
    )
    ids.discard(exclude_user_id if exclude_user_id is not None else event.user_id)
    for uid in ids:
        db.add(Notification(user_id=uid, title=title[:120], body=body[:400], link="/me/registrations", send_email=True))
    db.flush()
    return len(ids)


def list_for_user(db: Session, user: User, limit: int = 30) -> list[Notification]:
    return list(
        db.scalars(
            select(Notification).where(Notification.user_id == user.id)
            .order_by(Notification.created_at.desc(), Notification.id.desc()).limit(limit)
        )
    )


def unread_count(db: Session, user: User) -> int:
    return db.scalar(
        select(func.count()).select_from(Notification).where(Notification.user_id == user.id, Notification.read_at.is_(None))
    ) or 0


def mark_read(db: Session, user: User, notification_id: int | None = None) -> None:
    query = update(Notification).where(Notification.user_id == user.id, Notification.read_at.is_(None))
    if notification_id is not None:
        query = query.where(Notification.id == notification_id)
    db.execute(query.values(read_at=_now()))


# ---------- segundo plano ----------
def run_outbox(db: Session, batch: int = 50) -> int:
    """Envia os e-mails pendentes. SKIP LOCKED: vários processos podem rodar sem enviar em dobro."""
    rows = db.execute(
        select(Notification, User)
        .join(User, Notification.user_id == User.id)
        .where(Notification.send_email.is_(True), Notification.emailed_at.is_(None))
        .order_by(Notification.id)
        .limit(batch)
        .with_for_update(of=Notification, skip_locked=True)
    ).all()
    for notification, user in rows:
        if user.status == AccountStatus.ATIVADA:
            url = f"{settings.frontend_url}{notification.link}" if notification.link else None
            send_email(tpl.notification(user.email, user.name.split(" ")[0], notification.title, notification.body, url))
        notification.emailed_at = _now()  # mesmo se o envio falhar: não ficar tentando para sempre
    db.flush()
    return len(rows)


def send_reminders(db: Session) -> int:
    """Lembrete para quem tem ingresso pago/grátis de um evento que começa nas próximas `reminder_hours` horas."""
    now = _now()
    rows = db.execute(
        select(Registration, Event)
        .join(Ticket, Registration.ticket_id == Ticket.id)
        .join(Event, Ticket.event_id == Event.id)
        .where(
            Registration.paid_at.is_not(None),
            Registration.used_at.is_(None),
            Registration.reminded_at.is_(None),
            Event.active.is_(True),
            Event.starts_at > now,
            Event.starts_at <= now + timedelta(hours=settings.reminder_hours),
        )
        .with_for_update(of=Registration, skip_locked=True)
        .limit(200)
    ).all()
    for registration, event in rows:
        notify(
            db, registration.user_id, f"Lembrete: {event.title}",
            "O evento começa em breve. Leve o QR code do seu ingresso para a portaria.", "/me/registrations",
        )
        registration.reminded_at = now
    db.flush()
    return len(rows)


def purge_old(db: Session, days: int = 90) -> None:
    db.query(Notification).filter(Notification.created_at < _now() - timedelta(days=days)).delete()


def tick(db_factory) -> None:
    """Uma rodada do trabalhador (chamada a cada `notification_interval_seconds`)."""
    try:
        with db_factory() as db:
            from app.services import payments

            payments.release_expired(db)  # reserva vencida devolve a vaga, que vai para a lista de espera
            db.commit()
        with db_factory() as db:
            send_reminders(db)
            db.commit()
        with db_factory() as db:
            run_outbox(db)
            db.commit()
    except Exception:
        logger.exception("Falha no processamento de notificações")
