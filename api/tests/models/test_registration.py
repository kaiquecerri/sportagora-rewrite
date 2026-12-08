import pytest
from sqlalchemy.exc import IntegrityError

from tests.factories import make_registration, make_ticket, make_user


def test_registration_defaults(db):
    registration = make_registration(db)
    db.refresh(registration)

    assert registration.created_at is not None
    assert registration.paid_at is None
    assert registration.used_at is None
    assert registration.price_paid is None


def test_registration_price_cannot_be_negative(db):
    with pytest.raises(IntegrityError) as error:
        make_registration(db, price_paid=-5)

    assert "ck_registrations_price_paid_non_negative" in str(error.value)


def test_cannot_delete_ticket_that_has_registrations(db):
    ticket = make_ticket(db)
    make_registration(db, ticket=ticket)

    db.delete(ticket)
    with pytest.raises(IntegrityError) as error:
        db.flush()

    assert "fk_registrations_ticket_id_tickets" in str(error.value)


def test_cannot_delete_user_that_has_registrations(db):
    user = make_user(db)
    make_registration(db, user=user)

    db.delete(user)
    with pytest.raises(IntegrityError) as error:
        db.flush()

    assert "fk_registrations_user_id_users" in str(error.value)
