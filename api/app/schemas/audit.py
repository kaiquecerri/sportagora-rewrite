from datetime import datetime

from pydantic import BaseModel


class AuditRead(BaseModel):
    id: int
    actor_name: str | None
    action: str
    target_type: str
    target_id: int | None
    detail: str | None
    created_at: datetime


class AuditPage(BaseModel):
    items: list[AuditRead]
    total: int
    limit: int
    offset: int
