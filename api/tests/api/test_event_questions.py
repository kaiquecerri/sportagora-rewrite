"""Perguntas e respostas públicas na página do evento."""
from app.core.security import create_access_token
from app.models import AccountStatus, Notification, PermissionType
from tests.factories import make_event, make_user


def _h(user):
    return {"Authorization": f"Bearer {create_access_token(user.id)}"}


def _user(db, **kw):
    return make_user(db, status=AccountStatus.ATIVADA, **kw)


def test_ask_list_and_answer(client, db):
    owner = _user(db, permission=PermissionType.ORGANIZADOR)
    event = make_event(db, owner=owner)
    asker = _user(db, name="Pedro")

    r = client.post(f"/events/{event.id}/questions", json={"question": "Tem estacionamento?"}, headers=_h(asker))
    assert r.status_code == 201
    qid = r.json()["id"]
    assert r.json()["asker_name"] == "Pedro" and r.json()["answer"] is None

    titles = [n.title for n in db.query(Notification).filter(Notification.user_id == owner.id)]
    assert any("pergunta" in t.lower() for t in titles)

    listed = client.get(f"/events/{event.id}/questions").json()
    assert len(listed) == 1 and listed[0]["id"] == qid

    ans = client.put(f"/questions/{qid}/answer", json={"answer": "Sim, no local"}, headers=_h(owner))
    assert ans.status_code == 200 and ans.json()["answer"] == "Sim, no local" and ans.json()["answered_at"]

    titles_asker = [n.title for n in db.query(Notification).filter(Notification.user_id == asker.id)]
    assert any("respondida" in t.lower() for t in titles_asker)


def test_cannot_answer_twice_or_without_being_the_organizer(client, db):
    owner = _user(db, permission=PermissionType.ORGANIZADOR)
    event = make_event(db, owner=owner)
    asker = _user(db)
    stranger = _user(db, permission=PermissionType.ORGANIZADOR)

    qid = client.post(f"/events/{event.id}/questions", json={"question": "Qual o horário?"}, headers=_h(asker)).json()["id"]
    assert client.put(f"/questions/{qid}/answer", json={"answer": "10h"}, headers=_h(stranger)).status_code == 403
    assert client.put(f"/questions/{qid}/answer", json={"answer": "10h"}, headers=_h(owner)).status_code == 200
    assert client.put(f"/questions/{qid}/answer", json={"answer": "de novo"}, headers=_h(owner)).status_code == 409


def test_question_requires_login_and_event_must_exist(client, db):
    assert client.post("/events/999999/questions", json={"question": "Existe?"}, headers=_h(_user(db))).status_code == 404
    assert client.get("/events/999999/questions").status_code == 404
    r = client.post("/events/1/questions", json={"question": "Sem login"})
    assert r.status_code == 401
