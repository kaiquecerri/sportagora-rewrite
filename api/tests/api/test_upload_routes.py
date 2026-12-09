"""Rotas de upload: foto/banner do usuário, banner do evento e imagens dos esportes."""
import pytest

from app.core.config import settings
from app.core.security import create_access_token
from app.models import AccountStatus, PermissionType
from tests.factories import get_sport, make_event, make_user
from tests.imaging import make_image

C, O, A = PermissionType.COMUM, PermissionType.ORGANIZADOR, PermissionType.ADMINISTRADOR


def _user(db, permission=C):
    return make_user(db, status=AccountStatus.ATIVADA, permission=permission)


def _h(user):
    return {"Authorization": f"Bearer {create_access_token(user.id)}"}


def _file(data=None, name="foto.png", ctype="image/png"):
    return {"file": (name, make_image("PNG", (800, 600)) if data is None else data, ctype)}


def _on_disk(uploads, url):
    return (uploads / url.removeprefix("/uploads/")).is_file()


def _files(uploads):
    return sorted(p.name for p in uploads.rglob("*.webp"))


# ---------- /users/me/{icon|banner} ----------
@pytest.mark.parametrize(("field", "folder"), [("icon", "avatars"), ("banner", "user-banners")])
def test_user_can_upload_icon_and_banner(client, db, uploads, field, folder):
    user = _user(db)
    r = client.put(f"/users/me/{field}", files=_file(), headers=_h(user))
    assert r.status_code == 200
    url = r.json()[field]
    assert url.startswith(f"/uploads/{folder}/") and url.endswith(".webp")
    assert _on_disk(uploads, url)
    assert client.get("/users/me", headers=_h(user)).json()[field] == url  # persistiu


def test_replacing_an_image_deletes_the_old_file(client, db, uploads):
    user = _user(db)
    first = client.put("/users/me/icon", files=_file(), headers=_h(user)).json()["icon"]
    second = client.put("/users/me/icon", files=_file(), headers=_h(user)).json()["icon"]
    assert first != second
    assert not _on_disk(uploads, first)
    assert _on_disk(uploads, second)
    assert len(_files(uploads)) == 1  # nada de arquivos acumulando


def test_deleting_an_image_clears_the_field_and_the_file(client, db, uploads):
    user = _user(db)
    url = client.put("/users/me/icon", files=_file(), headers=_h(user)).json()["icon"]
    r = client.delete("/users/me/icon", headers=_h(user))
    assert r.status_code == 200 and r.json()["icon"] is None
    assert _files(uploads) == [] and not _on_disk(uploads, url)


def test_deleting_when_there_is_no_image_is_fine(client, db, uploads):
    r = client.delete("/users/me/banner", headers=_h(_user(db)))
    assert r.status_code == 200 and r.json()["banner"] is None


def test_each_user_only_changes_their_own_image(client, db, uploads):
    a, b = _user(db), _user(db)
    client.put("/users/me/icon", files=_file(), headers=_h(a))
    assert client.get("/users/me", headers=_h(b)).json()["icon"] is None


def test_upload_requires_login(client, uploads):
    assert client.put("/users/me/icon", files=_file()).status_code == 401
    assert client.delete("/users/me/icon").status_code == 401


def test_a_text_file_pretending_to_be_an_image_is_rejected(client, db, uploads):
    files = _file(b"<?php system($_GET['x']); ?>", name="foto.jpg", ctype="image/jpeg")
    r = client.put("/users/me/icon", files=files, headers=_h(_user(db)))
    assert r.status_code == 415
    assert _files(uploads) == []


def test_unsupported_real_image_format_is_rejected(client, db, uploads):
    gif = make_image("GIF", (50, 50))
    r = client.put("/users/me/icon", files=_file(gif, "a.gif", "image/gif"), headers=_h(_user(db)))
    assert r.status_code == 415


def test_oversized_upload_is_rejected_with_413(client, db, uploads, monkeypatch):
    monkeypatch.setattr(settings, "max_upload_mb", 1)
    big = b"\x89PNG" + b"0" * (1024 * 1024 + 10)
    r = client.put("/users/me/icon", files=_file(big), headers=_h(_user(db)))
    assert r.status_code == 413
    assert _files(uploads) == []


def test_missing_file_is_422(client, db, uploads):
    assert client.put("/users/me/icon", headers=_h(_user(db))).status_code == 422


@pytest.mark.parametrize("field", ["avatar", "email", "permission", "password_hash"])
def test_only_icon_and_banner_are_valid_targets(client, db, uploads, field):
    # impede, por exemplo, que o nome do campo na URL vire um campo qualquer do usuário
    assert client.put(f"/users/me/{field}", files=_file(), headers=_h(_user(db))).status_code == 422


def test_original_filename_never_reaches_the_disk(client, db, uploads):
    files = _file(name="../../etc/passwd.png")
    r = client.put("/users/me/icon", files=files, headers=_h(_user(db)))
    assert r.status_code == 200
    assert "etc" not in r.json()["icon"] and "passwd" not in r.json()["icon"]


# ---------- /events/{id}/banner ----------
def test_owner_sets_the_event_banner_and_it_appears_everywhere(client, db, uploads):
    org = _user(db, O)
    ev = make_event(db, owner=org)
    r = client.put(f"/events/{ev.id}/banner", files=_file(), headers=_h(org))
    assert r.status_code == 200
    url = r.json()["banner"]
    assert url.startswith("/uploads/events/") and _on_disk(uploads, url)
    assert client.get(f"/events/{ev.id}").json()["banner"] == url
    assert url in [e["banner"] for e in client.get("/events").json()["items"]]


def test_event_banner_can_be_replaced_but_not_removed(client, db, uploads):
    org = _user(db, O)
    ev = make_event(db, owner=org)
    first = client.put(f"/events/{ev.id}/banner", files=_file(), headers=_h(org)).json()["banner"]
    second = client.put(f"/events/{ev.id}/banner", files=_file(), headers=_h(org)).json()["banner"]
    assert not _on_disk(uploads, first) and _on_disk(uploads, second)
    # a capa é obrigatória: não existe rota para removê-la
    assert client.delete(f"/events/{ev.id}/banner", headers=_h(org)).status_code == 405
    assert client.get(f"/events/{ev.id}").json()["banner"] == second
    assert len(_files(uploads)) == 1


def test_event_banner_permissions(client, db, uploads):
    ev = make_event(db, owner=_user(db, O))
    url = f"/events/{ev.id}/banner"
    assert client.put(url, files=_file()).status_code == 401
    assert client.put(url, files=_file(), headers=_h(_user(db, C))).status_code == 403
    assert client.put(url, files=_file(), headers=_h(_user(db, O))).status_code == 403  # outro organizador
    assert client.put(url, files=_file(), headers=_h(_user(db, A))).status_code == 200  # admin pode
    assert len(_files(uploads)) == 1  # as tentativas negadas não gravaram nada... só a do admin


def test_event_banner_not_found_or_inactive(client, db, uploads):
    org = _user(db, O)
    assert client.put("/events/99999999/banner", files=_file(), headers=_h(org)).status_code == 404
    ev = make_event(db, owner=org, active=False)
    assert client.put(f"/events/{ev.id}/banner", files=_file(), headers=_h(org)).status_code == 404


def test_event_banner_invalid_image_changes_nothing(client, db, uploads):
    org = _user(db, O)
    ev = make_event(db, owner=org)
    good = client.put(f"/events/{ev.id}/banner", files=_file(), headers=_h(org)).json()["banner"]
    r = client.put(f"/events/{ev.id}/banner", files=_file(b"lixo"), headers=_h(org))
    assert r.status_code == 415
    assert client.get(f"/events/{ev.id}").json()["banner"] == good  # o banner antigo continua
    assert _on_disk(uploads, good)


# ---------- /sports/{id}/{icon|banner} (só admin) ----------
@pytest.mark.parametrize(("field", "folder"), [("icon", "sports"), ("banner", "sport-banners")])
def test_admin_sets_sport_images(client, db, uploads, field, folder):
    sport = get_sport(db)
    r = client.put(f"/sports/{sport.id}/{field}", files=_file(), headers=_h(_user(db, A)))
    assert r.status_code == 200
    url = r.json()[field]
    assert url.startswith(f"/uploads/{folder}/") and _on_disk(uploads, url)
    listed = {s["id"]: s for s in client.get("/sports").json()}
    assert listed[sport.id][field] == url  # aparece na lista pública


def test_sport_images_are_admin_only(client, db, uploads):
    sport = get_sport(db)
    url = f"/sports/{sport.id}/icon"
    assert client.put(url, files=_file()).status_code == 401
    for perm in (C, O):
        assert client.put(url, files=_file(), headers=_h(_user(db, perm))).status_code == 403
        assert client.delete(url, headers=_h(_user(db, perm))).status_code == 403
    assert _files(uploads) == []


def test_sport_image_replace_delete_and_not_found(client, db, uploads):
    admin = _user(db, A)
    sport = get_sport(db, "Vôlei")
    first = client.put(f"/sports/{sport.id}/icon", files=_file(), headers=_h(admin)).json()["icon"]
    second = client.put(f"/sports/{sport.id}/icon", files=_file(), headers=_h(admin)).json()["icon"]
    assert not _on_disk(uploads, first) and _on_disk(uploads, second)
    assert client.delete(f"/sports/{sport.id}/icon", headers=_h(admin)).json()["icon"] is None
    assert _files(uploads) == []
    assert client.put("/sports/9999/icon", files=_file(), headers=_h(admin)).status_code == 404
    assert client.delete("/sports/9999/icon", headers=_h(admin)).status_code == 404
    assert client.put(f"/sports/{sport.id}/name", files=_file(), headers=_h(admin)).status_code == 422
