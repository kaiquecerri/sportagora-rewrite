"""Perfil público: dados visíveis a qualquer pessoa."""
from datetime import UTC, datetime, timedelta

from app.models import AccountStatus
from tests.factories import make_event, make_registration, make_ticket, make_user


def test_public_profile_shows_history_badges_and_approved_photos(client, db, uploads):
    from app.models import EventPhoto

    owner = make_user(db, status=AccountStatus.ATIVADA)
    user = make_user(db, status=AccountStatus.ATIVADA)
    start = datetime.now(UTC) - timedelta(days=2)
    event = make_event(db, owner=owner, starts_at=start, ends_at=start + timedelta(hours=2))
    ticket = make_ticket(db, event, value=0, quantity=5)
    make_registration(db, user=user, ticket=ticket, used_at=datetime.now(UTC))
    db.add(EventPhoto(event_id=event.id, user_id=user.id, path="/uploads/gallery/a.webp", status="aprovada"))
    db.add(EventPhoto(event_id=event.id, user_id=user.id, path="/uploads/gallery/b.webp", status="pendente"))
    db.commit()

    r = client.get(f"/users/{user.id}/public")
    assert r.status_code == 200
    body = r.json()
    assert body["name"] == user.name and "email" not in body
    assert body["events_attended"] == 1 and [h["event_id"] for h in body["history"]] == [event.id]
    assert body["badges"][0]["unlocked"] is True
    assert [p["path"] for p in body["photos"]] == ["/uploads/gallery/a.webp"]  # pendente não aparece


def test_public_profile_404_for_missing_or_inactive(client, db):
    pending = make_user(db, status=AccountStatus.DESATIVADA)
    assert client.get("/users/999999/public").status_code == 404

    assert client.get(f"/users/{pending.id}/public").status_code == 404
