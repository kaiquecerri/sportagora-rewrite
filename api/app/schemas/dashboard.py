from datetime import date, datetime
from decimal import Decimal

from pydantic import BaseModel


class DashboardEvent(BaseModel):
    event_id: int
    title: str
    starts_at: datetime
    capacity: int
    confirmed: int
    pending: int
    checked_in: int
    waitlist: int
    revenue: Decimal


class DashboardDay(BaseModel):
    day: date
    count: int


class Dashboard(BaseModel):
    events: int
    confirmed: int
    checked_in: int
    waitlist: int
    revenue: Decimal
    per_event: list[DashboardEvent]
    last_days: list[DashboardDay]
