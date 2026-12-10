"""Denúncias de eventos e moderação."""
from datetime import UTC, datetime

from sqlalchemy import func, select, update
from sqlalchemy.exc import IntegrityError
from sqlalchemy.orm import Session, aliased

from app.core.exceptions import (
    AlreadyReportedError,
    EventNotFoundError,
    OwnEventReportError,
    ReportNotFoundError,
)
from app.models import Event, EventReport, User
from app.models.report import DISMISSED, OPEN, RESOLVED
from app.schemas.report import ReportAction, ReportCreate, ReportFilters, ReportRead
from app.services import notifications


def create_report(db: Session, user: User, event_id: int, data: ReportCreate) -> EventReport:
    event = db.scalar(select(Event).where(Event.id == event_id, Event.active.is_(True)))
    if event is None:
        raise EventNotFoundError("Evento não encontrado")
    if event.user_id == user.id:
        raise OwnEventReportError("Você não pode denunciar o seu próprio evento")
    report = EventReport(event_id=event.id, reporter_id=user.id, reason=data.reason, details=data.details or None)
    db.add(report)
    try:
        db.flush()
    except IntegrityError as exc:
        db.rollback()
        raise AlreadyReportedError("Você já denunciou este evento") from exc
    return report


def _rows(db: Session, where, limit: int, offset: int) -> tuple[list[ReportRead], int]:
    owner, reporter = aliased(User), aliased(User)
    open_count = (
        select(EventReport.event_id, func.count().label("n"))
        .where(EventReport.status == OPEN)
        .group_by(EventReport.event_id)
        .subquery()
    )
    base = (
        select(EventReport, Event, owner, reporter, func.coalesce(open_count.c.n, 0))
        .join(Event, EventReport.event_id == Event.id)
        .join(owner, Event.user_id == owner.id)
        .join(reporter, EventReport.reporter_id == reporter.id)
        .outerjoin(open_count, open_count.c.event_id == EventReport.event_id)
    )
    total = db.scalar(select(func.count()).select_from(EventReport).where(*where)) or 0
    rows = db.execute(
        base.where(*where).order_by(EventReport.created_at.desc(), EventReport.id.desc()).limit(limit).offset(offset)
    ).all()
    items = [
        ReportRead(
            id=r.id, reason=r.reason, details=r.details, status=r.status, created_at=r.created_at,
            resolved_at=r.resolved_at, event_id=e.id, event_title=e.title, event_active=e.active,
            owner_id=o.id, owner_name=o.name, reporter_name=rp.name, open_for_event=n,
        )
        for r, e, o, rp, n in rows
    ]
    return items, total


def list_reports(db: Session, f: ReportFilters) -> tuple[list[ReportRead], int]:
    where = [] if f.status == "todas" else [EventReport.status == f.status]
    return _rows(db, where, f.limit, f.offset)


def open_count(db: Session) -> int:
    return db.scalar(select(func.count()).select_from(EventReport).where(EventReport.status == OPEN)) or 0


def act(db: Session, admin: User, report_id: int, data: ReportAction) -> None:
    report = db.scalar(select(EventReport).where(EventReport.id == report_id).with_for_update())
    if report is None:
        raise ReportNotFoundError("Denúncia não encontrada")
    now = datetime.now(UTC)
    if data.action == "dismiss":
        report.status, report.resolved_at, report.resolved_by = DISMISSED, now, admin.id
    else:
        event = db.get(Event, report.event_id)
        if event.active:
            event.active = False
            notifications.notify_event_registrants(
                db, event, f"Evento cancelado: {event.title}",
                "Este evento foi removido da plataforma. Se você pagou, o organizador ou o suporte falará sobre o estorno.",
            )
            notifications.notify(
                db, event.user_id, "Seu evento foi removido",
                f"{event.title} saiu do ar após denúncias analisadas pela moderação.", None,
            )
        db.execute(
            update(EventReport)
            .where(EventReport.event_id == report.event_id, EventReport.status == OPEN)
            .values(status=RESOLVED, resolved_at=now, resolved_by=admin.id)
        )
    db.flush()
