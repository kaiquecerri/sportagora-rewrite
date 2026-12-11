"""Exportação CSV dos inscritos."""
from app.core.security import create_access_token
from app.models import AccountStatus, PermissionType
from tests.factories import make_event, make_registration, make_ticket, make_user


def _h(user):
    return {"Authorization": f"Bearer {create_access_token(user.id)}"}


def test_organizer_exports_attendees_csv(client, db):
    owner = make_user(db, status=AccountStatus.ATIVADA, permission=PermissionType.ORGANIZADOR)
    event = make_event(db, owner=owner)
    ticket = make_ticket(db, event, value=0, quantity=5)
    evil = make_user(db, name="=HYPERLINK(1)", status=AccountStatus.ATIVADA)
    make_registration(db, user=evil, ticket=ticket)

    r = client.get(f"/events/{event.id}/attendees.csv", headers=_h(owner))
    assert r.status_code == 200
    assert r.headers["content-type"].startswith("text/csv")
    assert "attachment" in r.headers["content-disposition"]
    body = r.text
    assert "nome,ingresso,situacao" in body
    assert "'=HYPERLINK(1)" in body  # neutraliza fórmula


def test_csv_forbidden_for_others(client, db):
    owner = make_user(db, status=AccountStatus.ATIVADA, permission=PermissionType.ORGANIZADOR)
    other = make_user(db, status=AccountStatus.ATIVADA, permission=PermissionType.ORGANIZADOR)
    event = make_event(db, owner=owner)
    assert client.get(f"/events/{event.id}/attendees.csv", headers=_h(other)).status_code == 403
    assert client.get("/events/999999/attendees.csv", headers=_h(owner)).status_code == 404
