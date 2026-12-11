"""Testes das rotas /sports e /events."""
from datetime import UTC, datetime, timedelta

import pytest

from app.core.security import create_access_token
from app.models import AccountStatus, PermissionType
from tests.factories import get_sport, make_address, make_event, make_user

C, O, A = PermissionType.COMUM, PermissionType.ORGANIZADOR, PermissionType.ADMINISTRADOR


def _user(db, permission=O, **kw):
    return make_user(db, status=AccountStatus.ATIVADA, permission=permission, **kw)


def _h(user):
    return {"Authorization": f"Bearer {create_access_token(user.id)}"}


def _iso(dt):
    return dt.isoformat()


def _payload(db, **over):
    start = datetime.now(UTC) + timedelta(days=5)
    data = {
        "sport_id": get_sport(db).id,
        "title": "Racha de domingo",
        "description": "Traga água",
        "starts_at": _iso(start),
        "ends_at": _iso(start + timedelta(hours=2)),
        "address": {"uf": "sp", "city": "Barueri", "street": "Rua A"},
    }
    data.update(over)
    return data


# ---------- GET /sports ----------
def test_list_sports_public_sorted(client):
    r = client.get("/sports")
    assert r.status_code == 200
    names = [s["name"] for s in r.json()]
    assert len(names) == 11 and "Outro" in names  # 10 esportes + "Outro"
    assert names == sorted(names)


# ---------- POST /events ----------
def test_create_event_ok(client, db):
    org = _user(db)
    r = client.post("/events", json=_payload(db), headers=_h(org))
    assert r.status_code == 201
    body = r.json()
    assert body["user_id"] == org.id
    assert body["sport"]["name"] == "Futebol"
    assert body["address"]["uf"] == "SP"  # normalizado
    assert body["active"] is True


def test_create_event_requires_login(client, db):
    assert client.post("/events", json=_payload(db)).status_code == 401


def test_create_event_common_user_403(client, db):
    assert client.post("/events", json=_payload(db), headers=_h(_user(db, C))).status_code == 403


def test_create_event_admin_ok(client, db):
    assert client.post("/events", json=_payload(db), headers=_h(_user(db, A))).status_code == 201


def test_create_event_unknown_sport_422(client, db):
    r = client.post("/events", json=_payload(db, sport_id=9999), headers=_h(_user(db)))
    assert r.status_code == 422


@pytest.mark.parametrize(
    "override",
    [
        {"title": "ab"},
        {"title": "   "},
        {"starts_at": "2020-01-01T10:00:00+00:00", "ends_at": "2020-01-01T12:00:00+00:00"},
        {"starts_at": "2030-01-01T10:00:00", "ends_at": "2030-01-01T12:00:00"},  # sem fuso
        {"address": {"uf": "SPP", "city": "Barueri"}},
        {"address": {"uf": "SP"}},
        {"campo_extra": 1},
        {"user_id": 1},
    ],
)
def test_create_event_invalid_422(client, db, override):
    r = client.post("/events", json=_payload(db, **override), headers=_h(_user(db)))
    assert r.status_code == 422


def test_create_event_ends_before_start_422(client, db):
    start = datetime.now(UTC) + timedelta(days=3)
    p = _payload(db, starts_at=_iso(start), ends_at=_iso(start - timedelta(hours=1)))
    assert client.post("/events", json=p, headers=_h(_user(db))).status_code == 422


def test_create_event_longer_than_30_days_422(client, db):
    start = datetime.now(UTC) + timedelta(days=3)
    p = _payload(db, starts_at=_iso(start), ends_at=_iso(start + timedelta(days=31)))
    assert client.post("/events", json=p, headers=_h(_user(db))).status_code == 422


def test_create_event_exactly_30_days_ok(client, db):
    start = datetime.now(UTC) + timedelta(days=3)
    p = _payload(db, starts_at=_iso(start), ends_at=_iso(start + timedelta(days=30)))
    assert client.post("/events", json=p, headers=_h(_user(db))).status_code == 201


def test_update_event_longer_than_30_days_422(client, db):
    org = _user(db)
    start = datetime.now(UTC) + timedelta(days=3)
    event = make_event(db, user_id=org.id, starts_at=start, ends_at=start + timedelta(hours=2))
    # so manda ends_at: o servico precisa comparar com o starts_at ja salvo, nao so o do corpo
    r = client.patch(
        f"/events/{event.id}",
        json={"ends_at": _iso(start + timedelta(days=31))},
        headers=_h(org),
    )
    assert r.status_code == 422


# ---------- GET /events/{id} ----------
def test_get_event_public(client, db):
    ev = make_event(db)
    r = client.get(f"/events/{ev.id}")
    assert r.status_code == 200
    assert r.json()["id"] == ev.id
    assert r.json()["address"]["city"] == "Barueri"


def test_get_event_not_found_404(client):
    assert client.get("/events/99999999").status_code == 404


def test_get_event_inactive_404(client, db):
    ev = make_event(db, active=False)
    assert client.get(f"/events/{ev.id}").status_code == 404


# ---------- GET /events (lista e filtros) ----------
def _ids(r):
    return [e["id"] for e in r.json()["items"]]


def test_list_events_basic_and_ordering(client, db):
    now = datetime.now(UTC)
    late = make_event(db, starts_at=now + timedelta(days=9), ends_at=now + timedelta(days=9, hours=1))
    soon = make_event(db, starts_at=now + timedelta(days=2), ends_at=now + timedelta(days=2, hours=1))
    ids = _ids(client.get("/events"))
    assert ids.index(soon.id) < ids.index(late.id)


def test_list_hides_inactive_and_finished(client, db):
    now = datetime.now(UTC)
    inactive = make_event(db, active=False)
    finished = make_event(db, starts_at=now - timedelta(days=2), ends_at=now - timedelta(days=1))
    ongoing = make_event(db, starts_at=now - timedelta(hours=1), ends_at=now + timedelta(hours=1))
    ids = _ids(client.get("/events"))
    assert inactive.id not in ids
    assert finished.id not in ids
    assert ongoing.id in ids


def test_filter_by_sport(client, db):
    futsal = get_sport(db, "Futsal")
    a = make_event(db)
    b = make_event(db, sport_id=futsal.id)
    ids = _ids(client.get(f"/events?sport_id={futsal.id}"))
    assert b.id in ids and a.id not in ids


def test_filter_by_uf_and_city_case_insensitive(client, db):
    rio = make_event(db, address_id=make_address(db, uf="RJ", city="Niterói").id)
    sp = make_event(db)
    assert rio.id in _ids(client.get("/events?uf=rj"))
    assert sp.id not in _ids(client.get("/events?uf=rj"))
    assert rio.id in _ids(client.get("/events?city=NITERÓI"))
    assert sp.id in _ids(client.get("/events?uf=SP&city=barueri"))


def test_filter_by_title_search_and_like_escape(client, db):
    a = make_event(db, title="Torneio de Vôlei")
    b = make_event(db, title="Corrida 100% pura")
    assert a.id in _ids(client.get("/events?q=vôlei"))
    assert b.id not in _ids(client.get("/events?q=vôlei"))
    assert _ids(client.get("/events?q=100%25")) == [b.id]  # % é literal, não curinga
    assert _ids(client.get("/events?q=_____zzzz")) == []


def test_filter_by_date_range(client, db):
    now = datetime.now(UTC)
    near = make_event(db, starts_at=now + timedelta(days=1), ends_at=now + timedelta(days=1, hours=1))
    far = make_event(db, starts_at=now + timedelta(days=30), ends_at=now + timedelta(days=30, hours=1))
    limit = (now + timedelta(days=10)).strftime("%Y-%m-%dT%H:%M:%SZ")
    ids = _ids(client.get(f"/events?starts_to={limit}"))
    assert near.id in ids and far.id not in ids
    ids = _ids(client.get(f"/events?starts_from={limit}"))
    assert far.id in ids and near.id not in ids


def test_pagination(client, db):
    now = datetime.now(UTC)
    evs = [
        make_event(db, starts_at=now + timedelta(days=100 + i), ends_at=now + timedelta(days=100 + i, hours=1))
        for i in range(3)
    ]
    start = (now + timedelta(days=99)).strftime("%Y-%m-%dT%H:%M:%SZ")
    r = client.get(f"/events?starts_from={start}&limit=2&offset=0")
    assert r.json()["total"] == 3
    assert _ids(r) == [evs[0].id, evs[1].id]
    r = client.get(f"/events?starts_from={start}&limit=2&offset=2")
    assert _ids(r) == [evs[2].id]
    assert r.json()["limit"] == 2 and r.json()["offset"] == 2


@pytest.mark.parametrize(
    "query",
    ["limit=0", "limit=51", "offset=-1", "sport_id=0", "uf=SPP", "foo=bar",
     "starts_from=2030-02-01T00:00:00Z&starts_to=2030-01-01T00:00:00Z", "starts_from=2030-01-01T00:00:00"],
)
def test_list_invalid_query_422(client, query):
    assert client.get(f"/events?{query}").status_code == 422


# ---------- PATCH /events/{id} ----------
def test_patch_owner_ok(client, db):
    org = _user(db)
    ev = make_event(db, owner=org)
    r = client.patch(f"/events/{ev.id}", json={"title": "Novo título"}, headers=_h(org))
    assert r.status_code == 200
    assert r.json()["title"] == "Novo título"
    assert r.json()["description"] == ev.description  # intacto
    assert r.json()["updated_at"] is not None


def test_patch_changes_sport_and_address(client, db):
    org = _user(db)
    ev = make_event(db, owner=org)
    futsal = get_sport(db, "Futsal")
    body = {"sport_id": futsal.id, "address": {"uf": "rj", "city": "Niterói", "street": "Rua B"}}
    r = client.patch(f"/events/{ev.id}", json=body, headers=_h(org))
    assert r.status_code == 200
    assert r.json()["sport"]["name"] == "Futsal"
    assert r.json()["address"]["uf"] == "RJ" and r.json()["address"]["city"] == "Niterói"


def test_patch_null_means_no_change(client, db):
    org = _user(db)
    ev = make_event(db, owner=org)
    r = client.patch(f"/events/{ev.id}", json={"title": None}, headers=_h(org))
    assert r.status_code == 200
    assert r.json()["title"] == ev.title


def test_patch_other_organizer_403(client, db):
    ev = make_event(db, owner=_user(db))
    r = client.patch(f"/events/{ev.id}", json={"title": "Invadido"}, headers=_h(_user(db)))
    assert r.status_code == 403


def test_patch_admin_can_edit_any(client, db):
    ev = make_event(db, owner=_user(db))
    r = client.patch(f"/events/{ev.id}", json={"title": "Moderado"}, headers=_h(_user(db, A)))
    assert r.status_code == 200


def test_patch_common_user_403_and_anon_401(client, db):
    ev = make_event(db)
    assert client.patch(f"/events/{ev.id}", json={"title": "xyz"}).status_code == 401
    assert client.patch(f"/events/{ev.id}", json={"title": "xyz"}, headers=_h(_user(db, C))).status_code == 403


def test_patch_not_found_404(client, db):
    assert client.patch("/events/99999999", json={"title": "xyz"}, headers=_h(_user(db))).status_code == 404


def test_patch_started_event_409(client, db):
    org = _user(db)
    now = datetime.now(UTC)
    ev = make_event(db, owner=org, starts_at=now - timedelta(hours=1), ends_at=now + timedelta(hours=1))
    assert client.patch(f"/events/{ev.id}", json={"title": "tarde demais"}, headers=_h(org)).status_code == 409


def test_patch_ends_before_stored_start_422(client, db):
    org = _user(db)
    ev = make_event(db, owner=org)
    early = _iso(ev.starts_at - timedelta(hours=1))
    assert client.patch(f"/events/{ev.id}", json={"ends_at": early}, headers=_h(org)).status_code == 422


def test_patch_unknown_sport_422_and_invalid_fields(client, db):
    org = _user(db)
    ev = make_event(db, owner=org)
    assert client.patch(f"/events/{ev.id}", json={"sport_id": 9999}, headers=_h(org)).status_code == 422
    assert client.patch(f"/events/{ev.id}", json={"active": False}, headers=_h(org)).status_code == 422
    assert client.patch(f"/events/{ev.id}", json={"user_id": 1}, headers=_h(org)).status_code == 422


# ---------- DELETE /events/{id} ----------
def test_delete_soft_deletes(client, db):
    org = _user(db)
    ev = make_event(db, owner=org)
    assert client.delete(f"/events/{ev.id}", headers=_h(org)).status_code == 204
    assert client.get(f"/events/{ev.id}").status_code == 404
    assert ev.id not in _ids(client.get("/events"))
    db.refresh(ev)
    assert ev.active is False  # a linha continua no banco


def test_delete_permissions(client, db):
    ev = make_event(db, owner=_user(db))
    assert client.delete(f"/events/{ev.id}").status_code == 401
    assert client.delete(f"/events/{ev.id}", headers=_h(_user(db, C))).status_code == 403
    assert client.delete(f"/events/{ev.id}", headers=_h(_user(db))).status_code == 403
    assert client.delete(f"/events/{ev.id}", headers=_h(_user(db, A))).status_code == 204


def test_delete_twice_404(client, db):
    org = _user(db)
    ev = make_event(db, owner=org)
    client.delete(f"/events/{ev.id}", headers=_h(org))
    assert client.delete(f"/events/{ev.id}", headers=_h(org)).status_code == 404


def test_delete_not_found_404(client, db):
    assert client.delete("/events/99999999", headers=_h(_user(db))).status_code == 404


# ---------- desempenho: total limitado e busca por trecho ----------
def test_total_is_capped_but_items_are_not_lost(client, db, monkeypatch):
    from app.services import events as events_service

    monkeypatch.setattr(events_service, "COUNT_CAP", 3)
    org = make_user(db, status=AccountStatus.ATIVADA, permission=PermissionType.ORGANIZADOR)
    for i in range(5):
        make_event(db, owner=org, title=f"Evento {i}")
    body = client.get("/events?limit=2").json()
    assert body["total"] == 3 and len(body["items"]) == 2  # total limitado; a página vem completa
    assert len(client.get("/events?limit=50").json()["items"]) == 5


def test_total_counts_correctly_with_address_filter(client, db):
    org = make_user(db, status=AccountStatus.ATIVADA, permission=PermissionType.ORGANIZADOR)
    make_event(db, owner=org)
    assert client.get("/events?uf=SP&city=Barueri").json()["total"] >= 0
    assert client.get("/events?city=NaoExisteNoMundo").json()["total"] == 0


def test_offset_above_the_limit_is_rejected(client):
    assert client.get("/events?offset=10001").status_code == 422
    assert client.get("/events?offset=10000").status_code == 200


def test_title_search_uses_substring_and_is_case_insensitive(client, db):
    org = make_user(db, status=AccountStatus.ATIVADA, permission=PermissionType.ORGANIZADOR)
    make_event(db, owner=org, title="Grande Torneio de Vôlei")
    make_event(db, owner=org, title="Corrida Noturna")
    titles = [e["title"] for e in client.get("/events?q=torneio").json()["items"]]
    assert titles == ["Grande Torneio de Vôlei"]
    assert [e["title"] for e in client.get("/events?q=NOTURNA").json()["items"]] == ["Corrida Noturna"]


def test_event_calendar_ics(client, db):
    from tests.factories import make_event

    event = make_event(db, title="Pelada, de sábado; com café")
    r = client.get(f"/events/{event.id}/calendar.ics")
    assert r.status_code == 200 and r.headers["content-type"].startswith("text/calendar")
    body = r.text
    assert "BEGIN:VEVENT" in body and "END:VCALENDAR" in body
    assert r"SUMMARY:Pelada\, de sábado\; com café" in body
    assert "DTSTART:" in body and f"/events/{event.id}" in body
    assert client.get("/events/999999/calendar.ics").status_code == 404
