"""Avaliações: só quem fez check-in e só depois do fim do evento."""
from datetime import UTC, datetime, timedelta

from app.core.security import create_access_token
from app.models import AccountStatus
from tests.factories import make_event, make_registration, make_ticket, make_user


def _h(user):
    return {"Authorization": f"Bearer {create_access_token(user.id)}"}


def _past_event(db):
    start = datetime.now(UTC) - timedelta(days=2)
    event = make_event(db, title="Pelada", starts_at=start, ends_at=start + timedelta(hours=2))
    return event, make_ticket(db, event, value=0, quantity=10)


def _attendee(db, ticket, name="Maria Silva", used=True):
    user = make_user(db, status=AccountStatus.ATIVADA, name=name)
    now = datetime.now(UTC)
    make_registration(db, user=user, ticket=ticket, paid_at=now, used_at=now if used else None)
    return user


def test_review_flow_and_summary(client, db):
    event, ticket = _past_event(db)
    maria, joao = _attendee(db, ticket), _attendee(db, ticket, name="João Souza")
    url = f"/events/{event.id}/reviews/me"
    assert client.get(url, headers=_h(maria)).json() == {"can_review": True, "rating": None, "comment": None}
    assert client.put(url, json={"rating": 5, "comment": "  Ótima!  "}, headers=_h(maria)).status_code == 204
    assert client.put(url, json={"rating": 4, "comment": "Boa"}, headers=_h(joao)).status_code == 204
    assert client.put(url, json={"rating": 3}, headers=_h(maria)).status_code == 204  # atualiza, não duplica
    assert client.get(url, headers=_h(maria)).json() == {"can_review": True, "rating": 3, "comment": None}

    data = client.get(f"/events/{event.id}/reviews").json()  # público
    assert data["count"] == 2 and data["average"] == 3.5
    assert [i["author"] for i in data["items"]] == ["Maria", "João"] or {i["author"] for i in data["items"]} == {"Maria", "João"}
    assert client.delete(url, headers=_h(maria)).status_code == 204
    assert client.get(f"/events/{event.id}/reviews").json()["count"] == 1


def test_only_attendees_of_finished_events(client, db):
    event, ticket = _past_event(db)
    absent = _attendee(db, ticket, used=False)
    stranger = make_user(db, status=AccountStatus.ATIVADA)
    url = f"/events/{event.id}/reviews/me"
    for u in (absent, stranger):
        assert client.get(url, headers=_h(u)).json()["can_review"] is False
        assert client.put(url, json={"rating": 5}, headers=_h(u)).status_code == 403

    future = make_event(db)
    t2 = make_ticket(db, future, value=0)
    early = _attendee(db, t2)  # com check-in mas o evento ainda não terminou
    assert client.put(f"/events/{future.id}/reviews/me", json={"rating": 5}, headers=_h(early)).status_code == 403


def test_review_validation_and_not_found(client, db):
    event, ticket = _past_event(db)
    me = _attendee(db, ticket)
    url = f"/events/{event.id}/reviews/me"
    assert client.put(url, json={"rating": 0}, headers=_h(me)).status_code == 422
    assert client.put(url, json={"rating": 6}, headers=_h(me)).status_code == 422
    assert client.put(url, json={"rating": 5, "comment": "x" * 501}, headers=_h(me)).status_code == 422
    assert client.get("/events/999999/reviews").status_code == 404
    assert client.get("/events/999999/reviews/me", headers=_h(me)).status_code == 404
    assert client.put("/events/999999/reviews/me", json={"rating": 5}, headers=_h(me)).status_code == 404
    assert client.put(url, json={"rating": 5}).status_code == 401
    assert client.get(f"/events/{event.id}/reviews").json() == {"average": None, "count": 0, "items": []}
