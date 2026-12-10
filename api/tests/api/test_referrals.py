"""Indicação com recompensa: cadastro com código de indicação e crédito no primeiro pagamento."""
from app.core.security import create_access_token
from app.models import AccountStatus, Notification, PermissionType
from tests.factories import make_event, make_ticket, make_user


def _h(user):
    return {"Authorization": f"Bearer {create_access_token(user.id)}"}


def _user(db, **kw):
    return make_user(db, status=AccountStatus.ATIVADA, **kw)


def test_my_referral_info(client, db):
    user = _user(db)
    r = client.get("/users/me/referral", headers=_h(user))
    assert r.status_code == 200
    assert r.json() == {"code": str(user.id), "credits_available": "0.00"}


def test_signup_with_referral_code_links_referrer(client, db):
    referrer = _user(db)
    r = client.post(
        "/auth/register",
        json={
            "name": "Novo Usuário", "email": "novo.usuario@teste.com", "password": "SenhaForte123!",
            "birth_date": "2000-01-01", "accept_terms": True, "referral_code": str(referrer.id),
        },
    )
    assert r.status_code == 202
    from app.models import Referral, User

    referred = db.query(User).filter(User.email == "novo.usuario@teste.com").one()
    referral = db.query(Referral).filter(Referral.referred_id == referred.id).one()
    assert referral.referrer_id == referrer.id and referral.rewarded is False


def test_invalid_or_self_referral_code_is_ignored(client, db):
    r = client.post(
        "/auth/register",
        json={
            "name": "Outro Usuário", "email": "outro.usuario@teste.com", "password": "SenhaForte123!",
            "birth_date": "2000-01-01", "accept_terms": True, "referral_code": "999999",
        },
    )
    assert r.status_code == 202
    from app.models import Referral

    assert db.query(Referral).count() == 0


def test_first_paid_registration_rewards_both_sides(client, db):
    referrer = _user(db)
    referred = _user(db)
    owner = _user(db, permission=PermissionType.ORGANIZADOR)
    event = make_event(db, owner=owner)
    ticket = make_ticket(db, event, value=30, quantity=3)

    from app.models import Referral

    db.add(Referral(referrer_id=referrer.id, referred_id=referred.id))
    db.commit()

    reg = client.post(f"/tickets/{ticket.id}/registrations", headers=_h(referred)).json()
    checkout = client.post(f"/registrations/{reg['id']}/payment", headers=_h(referred)).json()
    client.post(f"/payments/{checkout['payment_id']}/simulate", headers=_h(referred))

    assert client.get("/users/me/referral", headers=_h(referrer)).json()["credits_available"] == "10.00"
    assert client.get("/users/me/referral", headers=_h(referred)).json()["credits_available"] == "10.00"
    titles = [n.title for n in db.query(Notification).filter(Notification.user_id == referrer.id)]
    assert any("crédito de indicação" in t for t in titles)

    db.expire_all()
    assert db.query(Referral).filter(Referral.referred_id == referred.id).one().rewarded is True


def test_credit_discounts_the_next_paid_ticket(client, db):
    referred = _user(db)
    owner = _user(db, permission=PermissionType.ORGANIZADOR)
    event = make_event(db, owner=owner)
    ticket = make_ticket(db, event, value=30, quantity=3)

    from app.models import Payment, ReferralCredit

    db.add(ReferralCredit(user_id=referred.id, amount=10))
    db.commit()

    reg = client.post(f"/tickets/{ticket.id}/registrations", headers=_h(referred)).json()
    checkout = client.post(f"/registrations/{reg['id']}/payment", headers=_h(referred)).json()
    payment = db.get(Payment, checkout["payment_id"])
    assert payment.amount == 20
    assert client.get("/users/me/referral", headers=_h(referred)).json()["credits_available"] == "0.00"


def test_credit_fully_covering_price_confirms_registration_without_charge(client, db):
    referred = _user(db)
    owner = _user(db, permission=PermissionType.ORGANIZADOR)
    event = make_event(db, owner=owner)
    ticket = make_ticket(db, event, value=5, quantity=3)

    from app.models import ReferralCredit

    db.add(ReferralCredit(user_id=referred.id, amount=10))
    db.commit()

    reg = client.post(f"/tickets/{ticket.id}/registrations", headers=_h(referred)).json()
    r = client.post(f"/registrations/{reg['id']}/payment", headers=_h(referred))
    assert r.status_code == 200 and r.json()["paid"] is True
    mine = client.get("/users/me/registrations", headers=_h(referred)).json()[0]
    assert mine["status"] == "pago"
