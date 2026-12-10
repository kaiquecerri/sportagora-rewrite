from datetime import datetime, timedelta
from decimal import Decimal

from pydantic import BaseModel, Field, computed_field

from app.core.config import settings


class RegistrationRead(BaseModel):
    id: int
    ticket_id: int
    ticket_name: str
    event_id: int
    event_title: str
    event_starts_at: datetime
    created_at: datetime
    paid_at: datetime | None
    used_at: datetime | None
    price_paid: Decimal | None

    @computed_field
    @property
    def status(self) -> str:
        if self.used_at is not None:
            return "usado"
        if self.paid_at is not None:
            return "pago"
        return "pendente"

    @classmethod
    def build(cls, registration, ticket, event) -> "RegistrationRead":
        return cls(
            id=registration.id,
            ticket_id=ticket.id,
            ticket_name=ticket.name,
            event_id=event.id,
            event_title=event.title,
            event_starts_at=event.starts_at,
            created_at=registration.created_at,
            paid_at=registration.paid_at,
            used_at=registration.used_at,
            price_paid=registration.price_paid,
        )
