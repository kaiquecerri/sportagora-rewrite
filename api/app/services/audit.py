"""Log de auditoria das ações do administrador."""
from sqlalchemy import func, select
from sqlalchemy.orm import Session

from app.models import AuditLog, User


def record(
    db: Session, actor: User | None, action: str, target_type: str, target_id: int | None = None,
    detail: str | None = None,
) -> None:
    db.add(AuditLog(
        actor_id=actor.id if actor else None, action=action, target_type=target_type,
        target_id=target_id, detail=detail[:300] if detail else None,
    ))


def list_logs(db: Session, limit: int, offset: int) -> tuple[list[tuple[AuditLog, str | None]], int]:
    total = db.scalar(select(func.count()).select_from(AuditLog))
    rows = db.execute(
        select(AuditLog, User.name)
        .outerjoin(User, User.id == AuditLog.actor_id)
        .order_by(AuditLog.id.desc())
        .limit(limit)
        .offset(offset)
    ).all()
    return [(log, name) for log, name in rows], total
