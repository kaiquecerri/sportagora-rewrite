from datetime import datetime, timedelta, timezone

import pytest
from sqlalchemy import func, select
from sqlalchemy.exc import IntegrityError

from app.models import Ticket
from tests.factories import make_event, make_ticket


def test_event_defaults(db):
    event = make_event(db)
    db.refresh(event)

    assert event.active is True
    assert event.created_at is not None
    assert event.updated_at is None


def test_event_cannot_end_before_it_starts(db):
    start = datetime.now(timezone.utc) + timedelta(days=1)

    with pytest.raises(IntegrityError) as error:
        make_event(db, starts_at=start, ends_at=start - timedelta(hours=1))

    assert "ck_events_dates" in str(error.value)


def test_event_cannot_end_exactly_when_it_starts(db):
    start = datetime.now(timezone.utc) + timedelta(days=1)

    with pytest.raises(IntegrityError) as error:
        make_event(db, starts_at=start, ends_at=start)

    assert "ck_events_dates" in str(error.value)


def test_event_requires_existing_sport(db):
    with pytest.raises(IntegrityError) as error:
        make_event(db, sport_id=32000)

    assert "fk_events_sport_id_sports" in str(error.value)


def test_deleting_event_deletes_its_tickets(db):
    event = make_event(db)
    make_ticket(db, event=event, name="Inteira")
    make_ticket(db, event=event, name="Meia")

    db.delete(event)
    db.flush()

    remaining = db.scalar(
        select(func.count()).select_from(Ticket).where(Ticket.event_id == event.id)
    )
    assert remaining == 0
