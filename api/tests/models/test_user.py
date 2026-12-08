import pytest
from sqlalchemy import text
from sqlalchemy.exc import IntegrityError

from app.models import AccountStatus, PermissionType
from tests.factories import make_event, make_user


def test_user_defaults(db):
    user = make_user(db)
    db.refresh(user)

    assert user.id is not None
    assert user.permission == PermissionType.COMUM
    assert user.status == AccountStatus.DESATIVADA
    assert user.created_at is not None
    assert user.deleted_at is None


def test_enum_is_stored_by_value_not_by_name(db):
    user = make_user(db, permission=PermissionType.ORGANIZADOR)

    stored = db.execute(
        text("SELECT permission::text FROM users WHERE id = :id"), {"id": user.id}
    ).scalar()

    assert stored == "organizador"


def test_email_must_be_unique(db):
    make_user(db, email="duplicado@teste.com")

    with pytest.raises(IntegrityError) as error:
        make_user(db, email="duplicado@teste.com")

    assert "uq_users_email" in str(error.value)


def test_cannot_delete_user_that_owns_events(db):
    owner = make_user(db)
    make_event(db, owner=owner)

    db.delete(owner)
    with pytest.raises(IntegrityError) as error:
        db.flush()

    assert "fk_events_user_id_users" in str(error.value)
