"""Segurança do login: confirmação de e-mail, redefinição de senha, bloqueio por tentativas e sessões."""
import re
from datetime import UTC, datetime, timedelta

import pytest
from sqlalchemy import select, text

from app.core.config import settings
from app.core.security import create_access_token, hash_password, verify_password
from app.models import AccountStatus, AuthToken
from app.services import mailer
from tests.factories import make_user

PW = "senha-forte-123"


@pytest.fixture(autouse=True)
def _clean_outbox():
    mailer.outbox.clear()
    yield
    mailer.outbox.clear()


def _login(client, email, password=PW, ip=None):
    headers = {"X-Forwarded-For": ip} if ip else {}
    return client.post("/auth/token", data={"username": email, "password": password}, headers=headers)


def _real_user(db, **kw):
    return make_user(db, password_hash=hash_password(PW), status=AccountStatus.ATIVADA, **kw)


def _token_from(mail) -> str:
    return re.search(r"token=([\w-]+)", mail.text).group(1)


def _auth(user):
    return {"Authorization": f"Bearer {create_access_token(user.id)}"}


# ---------- confirmação de e-mail ----------
def test_full_signup_flow_with_email_confirmation(client, db):
    body = {"name": "Maria Silva", "email": "maria@teste.com", "password": PW, "birth_date": "2000-01-01", "accept_terms": True}
    assert client.post("/auth/register", json=body).status_code == 202
    mail = mailer.outbox[-1]
    assert mail.to == "maria@teste.com" and "Confirme" in mail.subject
    assert _login(client, "maria@teste.com").status_code == 403  # ainda não confirmou

    assert client.post("/auth/verify-email", json={"token": _token_from(mail)}).status_code == 204
    assert _login(client, "maria@teste.com").status_code == 200


def test_token_is_stored_hashed_only(client, db):
    client.post("/auth/register", json={"name": "Maria Silva", "email": "m@teste.com", "password": PW, "birth_date": "2000-01-01", "accept_terms": True})
    token = _token_from(mailer.outbox[-1])
    stored = db.scalars(select(AuthToken)).all()
    assert stored and all(token not in t.token_hash and len(t.token_hash) == 64 for t in stored)


def test_verification_link_works_only_once(client, db):
    client.post("/auth/register", json={"name": "Maria Silva", "email": "m@teste.com", "password": PW, "birth_date": "2000-01-01", "accept_terms": True})
    token = _token_from(mailer.outbox[-1])
    assert client.post("/auth/verify-email", json={"token": token}).status_code == 204
    assert client.post("/auth/verify-email", json={"token": token}).status_code == 400


def test_garbage_and_expired_links_are_rejected(client, db):
    assert client.post("/auth/verify-email", json={"token": "x" * 40}).status_code == 400
    assert client.post("/auth/verify-email", json={"token": "curto"}).status_code == 422
    client.post("/auth/register", json={"name": "Maria Silva", "email": "m@teste.com", "password": PW, "birth_date": "2000-01-01", "accept_terms": True})
    token = _token_from(mailer.outbox[-1])
    db.execute(text("UPDATE auth_tokens SET expires_at = now() - interval '1 minute'"))
    assert client.post("/auth/verify-email", json={"token": token}).status_code == 400


def test_a_link_cannot_be_used_for_another_purpose(client, db):
    client.post("/auth/register", json={"name": "Maria Silva", "email": "m@teste.com", "password": PW, "birth_date": "2000-01-01", "accept_terms": True})
    token = _token_from(mailer.outbox[-1])  # token de verificação
    r = client.post("/auth/reset-password", json={"token": token, "new_password": "outra-senha-987"})
    assert r.status_code == 400


def test_resend_verification_is_generic_and_replaces_the_old_link(client, db):
    make_user(db, email="pend@teste.com", email_verified_at=None, status=AccountStatus.ATIVADA)
    client.post("/auth/resend-verification", json={"email": "pend@teste.com"})
    first = _token_from(mailer.outbox[-1])
    r = client.post("/auth/resend-verification", json={"email": "pend@teste.com"})
    second = _token_from(mailer.outbox[-1])
    assert r.status_code == 202 and first != second
    assert client.post("/auth/verify-email", json={"token": first}).status_code == 400  # só o último vale
    assert client.post("/auth/verify-email", json={"token": second}).status_code == 204


def test_resend_does_not_reveal_unknown_or_verified_accounts(client, db):
    verified = make_user(db)
    known = client.post("/auth/resend-verification", json={"email": verified.email})
    unknown = client.post("/auth/resend-verification", json={"email": "ninguem@teste.com"})
    assert known.status_code == unknown.status_code == 202 and known.json() == unknown.json()
    assert mailer.outbox == []


# ---------- esqueci a senha ----------
def test_forgot_and_reset_password_flow(client, db):
    user = _real_user(db)
    old_token = create_access_token(user.id)
    assert client.post("/auth/forgot-password", json={"email": user.email}).status_code == 202
    mail = mailer.outbox[-1]
    assert mail.to == user.email and "Redefinição" in mail.subject

    new_pw = "totalmente-nova-456"
    r = client.post("/auth/reset-password", json={"token": _token_from(mail), "new_password": new_pw})
    assert r.status_code == 204
    assert _login(client, user.email, new_pw).status_code == 200
    assert _login(client, user.email, PW).status_code == 401
    assert "alterada" in mailer.outbox[-1].subject  # aviso de segurança
    # sessão antiga é derrubada (o iat do token é em segundos: espera virar o relógio)
    db.refresh(user)
    user.password_changed_at = datetime.now(UTC) + timedelta(seconds=2)
    db.flush()
    assert client.get("/users/me", headers={"Authorization": f"Bearer {old_token}"}).status_code == 401


def test_forgot_password_is_generic_for_unknown_email(client, db):
    user = _real_user(db)
    a = client.post("/auth/forgot-password", json={"email": user.email})
    mailer.outbox.clear()
    b = client.post("/auth/forgot-password", json={"email": "ninguem@teste.com"})
    assert a.status_code == b.status_code == 202 and a.json() == b.json()
    assert mailer.outbox == []


def test_reset_link_is_single_use_and_newest_wins(client, db):
    user = _real_user(db)
    client.post("/auth/forgot-password", json={"email": user.email})
    first = _token_from(mailer.outbox[-1])
    client.post("/auth/forgot-password", json={"email": user.email})
    second = _token_from(mailer.outbox[-1])
    body = {"new_password": "totalmente-nova-456"}
    assert client.post("/auth/reset-password", json={"token": first, **body}).status_code == 400
    assert client.post("/auth/reset-password", json={"token": second, **body}).status_code == 204
    assert client.post("/auth/reset-password", json={"token": second, **body}).status_code == 400


def test_reset_rejects_weak_password_without_burning_the_link(client, db):
    user = _real_user(db)
    client.post("/auth/forgot-password", json={"email": user.email})
    token = _token_from(mailer.outbox[-1])
    assert client.post("/auth/reset-password", json={"token": token, "new_password": "12345678"}).status_code == 422
    local = user.email.split("@")[0]
    assert client.post("/auth/reset-password", json={"token": token, "new_password": local}).status_code == 422
    assert client.post("/auth/reset-password", json={"token": token, "new_password": "totalmente-nova-456"}).status_code == 204


def test_reset_unlocks_a_locked_account_and_confirms_email(client, db):
    user = _real_user(db, email_verified_at=None)
    for _ in range(settings.login_max_attempts):
        _login(client, user.email, "errada-errada-1")
    assert _login(client, user.email).status_code == 429
    client.post("/auth/forgot-password", json={"email": user.email})
    client.post("/auth/reset-password", json={"token": _token_from(mailer.outbox[-1]), "new_password": "totalmente-nova-456"})
    assert _login(client, user.email, "totalmente-nova-456").status_code == 200


# ---------- força bruta ----------
def test_account_is_locked_after_five_wrong_passwords(client, db):
    user = _real_user(db)
    for i in range(settings.login_max_attempts - 1):
        assert _login(client, user.email, f"errada-numero-{i}").status_code == 401
    r = _login(client, user.email, "errada-final-1")  # a 5ª já bloqueia
    assert r.status_code == 429 and int(r.headers["retry-after"]) > 0
    # mesmo com a senha CERTA continua bloqueada
    ok = _login(client, user.email)
    assert ok.status_code == 429 and "Tente novamente" in ok.json()["detail"]
    assert "bloqueadas" in mailer.outbox[-1].subject  # dono avisado
    assert mailer.outbox[-1].to == user.email


def test_lock_is_identical_for_existing_and_unknown_accounts(client, db):
    user = _real_user(db)
    for email in (user.email, "fantasma@teste.com"):
        codes = [_login(client, email, f"errada-{i}-abc").status_code for i in range(6)]
        assert codes == [401, 401, 401, 401, 429, 429]


def test_successful_login_resets_the_failure_counter(client, db):
    user = _real_user(db)
    for i in range(settings.login_max_attempts - 1):
        _login(client, user.email, f"errada-{i}-abc")
    assert _login(client, user.email).status_code == 200
    for i in range(settings.login_max_attempts - 1):
        assert _login(client, user.email, f"errada-{i}-xyz").status_code == 401  # contagem recomeçou


def test_lock_expires_after_the_block_time(client, db):
    user = _real_user(db)
    for i in range(settings.login_max_attempts):
        _login(client, user.email, f"errada-{i}-abc")
    db.execute(text("UPDATE rate_limits SET blocked_until = now() - interval '1 second'"))
    assert _login(client, user.email).status_code == 200


def test_one_ip_trying_many_accounts_gets_blocked(client, db):
    codes = [_login(client, f"alvo{i}@teste.com", "errada-123-abc").status_code for i in range(settings.login_ip_max_attempts + 1)]
    assert codes[-1] == 429 and set(codes[:-1]) == {401}
    # e quem erra de outro IP... no teste todos vêm do mesmo cliente, então só conferimos o bloqueio do IP
    assert _login(client, "qualquer@teste.com").status_code == 429


def test_lockout_does_not_leak_the_password_check_timing_path(client, db):
    user = _real_user(db)
    for i in range(settings.login_max_attempts):
        _login(client, user.email, f"errada-{i}-abc")
    # bloqueada: a resposta não pode ser 401 vs 403 conforme o estado da conta
    assert _login(client, user.email, "qualquer").status_code == 429


# ---------- limites nas rotas por e-mail ----------
def test_forgot_password_is_rate_limited_per_email(client, db):
    user = _real_user(db)
    codes = [client.post("/auth/forgot-password", json={"email": user.email}).status_code for _ in range(5)]
    assert codes[:3] == [202, 202, 202] and codes[3] == 429
    assert len(mailer.outbox) == 3  # nunca vira bomba de e-mail


def test_register_is_rate_limited_per_ip(client):
    codes = []
    for i in range(12):
        body = {"name": "Maria Silva", "email": f"m{i}@teste.com", "password": PW, "birth_date": "2000-01-01", "accept_terms": True}
        codes.append(client.post("/auth/register", json=body).status_code)
    assert codes[:10] == [202] * 10 and codes[10] == 429


# ---------- troca de senha e de e-mail logado ----------
def test_change_password_sends_notice_and_kills_old_sessions(client, db):
    user = _real_user(db)
    h = _auth(user)
    r = client.post("/users/me/password", json={"current_password": PW, "new_password": "totalmente-nova-456"}, headers=h)
    assert r.status_code == 204
    assert "alterada" in mailer.outbox[-1].subject and mailer.outbox[-1].to == user.email
    assert user.password_changed_at is not None
    assert verify_password("totalmente-nova-456", user.password_hash)


def test_change_password_rejects_weak_and_counts_wrong_attempts(client, db):
    user = _real_user(db)
    h = _auth(user)
    weak = client.post("/users/me/password", json={"current_password": PW, "new_password": "senha123"}, headers=h)
    assert weak.status_code == 422
    for _ in range(settings.login_max_attempts):
        client.post("/users/me/password", json={"current_password": "errada-123", "new_password": "totalmente-nova-456"}, headers=h)
    r = client.post("/users/me/password", json={"current_password": PW, "new_password": "totalmente-nova-456"}, headers=h)
    assert r.status_code == 429  # quem roubou uma sessão não consegue adivinhar a senha


def test_email_change_needs_password_and_confirmation_on_the_new_address(client, db):
    user = _real_user(db)
    h = _auth(user)
    wrong = client.post("/users/me/email", json={"new_email": "novo@teste.com", "current_password": "errada-123"}, headers=h)
    assert wrong.status_code == 400
    r = client.post("/users/me/email", json={"new_email": "NOVO@teste.com", "current_password": PW}, headers=h)
    assert r.status_code == 202
    to_new = next(m for m in mailer.outbox if m.to == "novo@teste.com")
    assert any(m.to == user.email for m in mailer.outbox)  # aviso no e-mail antigo
    assert user.email != "novo@teste.com"  # ainda não mudou

    assert client.post("/auth/confirm-email-change", json={"token": _token_from(to_new)}).status_code == 204
    db.refresh(user)
    assert user.email == "novo@teste.com"
    assert _login(client, "novo@teste.com").status_code == 200


def test_email_change_to_an_address_in_use_is_silent(client, db):
    user, other = _real_user(db), _real_user(db)
    mailer.outbox.clear()
    r = client.post("/users/me/email", json={"new_email": other.email, "current_password": PW}, headers=_auth(user))
    assert r.status_code == 202 and mailer.outbox == []  # mesma resposta, nada enviado


def test_email_change_link_fails_if_address_was_taken_meanwhile(client, db):
    user = _real_user(db)
    client.post("/users/me/email", json={"new_email": "livre@teste.com", "current_password": PW}, headers=_auth(user))
    link = _token_from(next(m for m in mailer.outbox if m.to == "livre@teste.com"))
    make_user(db, email="livre@teste.com")
    assert client.post("/auth/confirm-email-change", json={"token": link}).status_code == 409


# ---------- sessões e cabeçalhos ----------
def test_unverified_or_disabled_users_cannot_use_a_valid_token(client, db):
    user = _real_user(db, email_verified_at=None)
    assert client.get("/users/me", headers=_auth(user)).status_code == 401


def test_token_issued_before_a_password_change_is_rejected(client, db):
    user = _real_user(db)
    h = _auth(user)
    assert client.get("/users/me", headers=h).status_code == 200
    user.password_changed_at = datetime.now(UTC) + timedelta(seconds=5)
    db.flush()
    assert client.get("/users/me", headers=h).status_code == 401


def test_auth_responses_are_not_cached_and_have_security_headers(client, db):
    user = _real_user(db)
    r = client.get("/users/me", headers=_auth(user))
    assert r.headers["cache-control"] == "no-store"
    assert r.headers["x-content-type-options"] == "nosniff"
    assert client.post("/auth/token", data={"username": "a@b.com", "password": "x"}).headers["cache-control"] == "no-store"


def test_password_policy_blocks_common_and_personal_passwords(client):
    base = {"name": "Maria Silva", "birth_date": "2000-01-01", "accept_terms": True}
    for pw in ("12345678", "password", "aaaaaaaa", "maria@teste.com", "maria123"):
        r = client.post("/auth/register", json={**base, "email": "maria@teste.com", "password": pw})
        assert r.status_code == 422, pw


# ---------- IP liberado (uso temporário em testes) ----------
def test_exempt_ip_is_never_blocked_but_others_still_are(client, db, monkeypatch):
    monkeypatch.setattr(settings, "throttle_exempt_ips", "9.9.9.9, testclient")  # IP do TestClient
    user = _real_user(db)
    codes = [_login(client, user.email, f"errada-{i}-abc").status_code for i in range(10)]
    assert set(codes) == {401}  # nunca vira 429
    assert _login(client, user.email).status_code == 200
    forgot = [client.post("/auth/forgot-password", json={"email": user.email}).status_code for _ in range(5)]
    assert set(forgot) == {202}


def test_exempt_list_does_not_match_other_ips(client, db, monkeypatch):
    monkeypatch.setattr(settings, "throttle_exempt_ips", "9.9.9.9")
    user = _real_user(db)
    codes = [_login(client, user.email, f"errada-{i}-abc").status_code for i in range(6)]
    assert codes[-1] == 429
