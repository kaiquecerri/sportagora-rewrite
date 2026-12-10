from datetime import datetime
from typing import Annotated, Literal

from pydantic import BaseModel, ConfigDict, Field, StringConstraints

Reason = Literal["enganoso", "ilegal", "ofensivo", "spam", "outro"]


class ReportCreate(BaseModel):
    model_config = ConfigDict(extra="forbid")

    reason: Reason
    details: Annotated[str | None, StringConstraints(strip_whitespace=True, max_length=500)] = None


class ReportRead(BaseModel):
    id: int
    reason: str
    details: str | None
    status: str
    created_at: datetime
    resolved_at: datetime | None
    event_id: int
    event_title: str
    event_active: bool
    owner_id: int
    owner_name: str
    reporter_name: str
    open_for_event: int  # quantas denúncias abertas o evento tem


class ReportPage(BaseModel):
    items: list[ReportRead]
    total: int
    limit: int
    offset: int


class ReportFilters(BaseModel):
    model_config = ConfigDict(extra="forbid")

    status: str = Field(default="aberta", pattern="^(aberta|resolvida|descartada|todas)$")
    limit: int = Field(default=10, ge=1, le=50)
    offset: int = Field(default=0, ge=0, le=100_000)


class ReportAction(BaseModel):
    model_config = ConfigDict(extra="forbid")

    # descartar = denúncia sem fundamento; remover = tira o evento do ar e resolve as denúncias dele
    action: Literal["dismiss", "remove_event"]
