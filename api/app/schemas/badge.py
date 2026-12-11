from datetime import datetime

from pydantic import BaseModel


class BadgeRead(BaseModel):
    threshold: int
    name: str
    icon: str
    unlocked: bool


class HistoryItem(BaseModel):
    event_id: int
    title: str
    sport: str
    starts_at: datetime


class PublicPhoto(BaseModel):
    path: str
    kind: str  # 'event' | 'place'
    target_id: int
    target_name: str


class PublicProfile(BaseModel):
    id: int
    name: str
    icon: str | None
    banner: str | None
    member_since: datetime
    events_attended: int
    badges: list[BadgeRead]
    history: list[HistoryItem]
    photos: list[PublicPhoto]
