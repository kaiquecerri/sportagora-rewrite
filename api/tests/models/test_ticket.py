import pytest
from sqlalchemy.exc import IntegrityError

from tests.factories import make_ticket


def test_ticket_defaults(db):
    ticket = make_ticket(db)
    db.refresh(ticket)

    assert ticket.sold == 0
    assert ticket.quantity == 10


def test_ticket_cannot_sell_more_than_available(db):
    with pytest.raises(IntegrityError) as error:
        make_ticket(db, quantity=5, sold=6)

    assert "ck_tickets_sold_lte_quantity" in str(error.value)


def test_ticket_can_sell_exactly_all_available(db):
    ticket = make_ticket(db, quantity=5, sold=5)

    assert ticket.sold == ticket.quantity


def test_ticket_value_cannot_be_negative(db):
    with pytest.raises(IntegrityError) as error:
        make_ticket(db, value=-1)

    assert "ck_tickets_value_non_negative" in str(error.value)


def test_ticket_quantity_cannot_be_negative(db):
    with pytest.raises(IntegrityError) as error:
        make_ticket(db, quantity=-1, sold=0)

    assert "ck_tickets_quantity_non_negative" in str(error.value)


def test_ticket_sold_cannot_be_negative(db):
    with pytest.raises(IntegrityError) as error:
        make_ticket(db, sold=-1)

    assert "ck_tickets_sold_non_negative" in str(error.value)
