"""Selos de participação: desbloqueados por quantidade de eventos concluídos."""
from datetime import UTC, datetime

from app.core.security import create_access_token
from app.models import AccountStatus
from tests.factories import make_event, make_registration, make_ticket, make_user


def _h(user):
    return {"Authorization": f"Bearer {create_access_token(user.id)}"}


def _user(db, **kw):
    return make_user(db, status=AccountStatus.ATIVADA, **kw)


def test_no_badges_unlocked_for_a_new_user(client, db):
    user = _user(db)
    r = client.get("/users/me/badges", headers=_h(user))
    assert r.status_code == 200
    assert all(not b["unlocked"] for b in r.json())


def test_first_badge_unlocks_after_one_completed_event(client, db):
    owner = _user(db)
    user = _user(db)
    now = datetime.now(UTC)
    for _ in range(1):
        event = make_event(db, owner=owner)
        ticket = make_ticket(db, event, value=0, quantity=5)
        make_registration(db, user=user, ticket=ticket, used_at=now)
    db.commit()

    badges = client.get("/users/me/badges", headers=_h(user)).json()
    by_threshold = {b["threshold"]: b["unlocked"] for b in badges}
    assert by_threshold[1] is True
    assert by_threshold[5] is False


def test_fifth_badge_unlocks_after_five_completed_events(client, db):
    owner = _user(db)
    user = _user(db)
    now = datetime.now(UTC)
    for _ in range(5):
        event = make_event(db, owner=owner)
        ticket = make_ticket(db, event, value=0, quantity=5)
        make_registration(db, user=user, ticket=ticket, used_at=now)
    db.commit()

    badges = client.get("/users/me/badges", headers=_h(user)).json()
    by_threshold = {b["threshold"]: b["unlocked"] for b in badges}
    assert by_threshold[1] is True and by_threshold[5] is True
    assert by_threshold[10] is False
