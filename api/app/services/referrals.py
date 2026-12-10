"""Indicação com recompensa: quem indica e quem é indicado ganham crédito quando o indicado paga o primeiro ingresso."""
from decimal import Decimal

from sqlalchemy import func, select
from sqlalchemy.orm import Session

from app.models import Referral, ReferralCredit, User

REWARD = Decimal("10.00")


def record_signup(db: Session, referral_code: str | None, referred: User) -> None:
    """Chame no cadastro: liga o novo usuário a quem o indicou, se o código for válido."""
    if not referral_code or not referral_code.strip().isdigit():
        return
    referrer_id = int(referral_code.strip())
    if referrer_id == referred.id or db.get(User, referrer_id) is None:
        return
    db.add(Referral(referrer_id=referrer_id, referred_id=referred.id))


def reward_first_payment(db: Session, paying_user_id: int) -> None:
    """Chame quando uma inscrição é confirmada como paga: premia a indicação, uma vez só."""
    from app.services import notifications

    referral = db.scalar(
        select(Referral).where(Referral.referred_id == paying_user_id, Referral.rewarded.is_(False))
    )
    if referral is None:
        return
    referral.rewarded = True
    for beneficiary_id in (referral.referrer_id, referral.referred_id):
        db.add(ReferralCredit(user_id=beneficiary_id, amount=REWARD))
        notifications.notify(
            db, beneficiary_id, "Você ganhou um crédito de indicação!",
            f"R$ {REWARD:.2f} de crédito para usar no próximo ingresso pago.", "/me",
        )


def available_credit(db: Session, user_id: int) -> ReferralCredit | None:
    return db.scalar(
        select(ReferralCredit).where(ReferralCredit.user_id == user_id, ReferralCredit.consumed.is_(False)).limit(1)
    )


def referral_link_code(user: User) -> str:
    return str(user.id)


def total_available_credit(db: Session, user_id: int) -> Decimal:
    total = db.scalar(
        select(func.coalesce(func.sum(ReferralCredit.amount), Decimal(0))).where(
            ReferralCredit.user_id == user_id, ReferralCredit.consumed.is_(False)
        )
    )
    return Decimal(total).quantize(Decimal("0.01"))
