from fastapi import APIRouter

from app.api.deps import CurrentUser, DbSession
from app.schemas import ReferralInfo
from app.services import referrals as referrals_service

router = APIRouter(tags=["referrals"])


@router.get("/users/me/referral", response_model=ReferralInfo)
def my_referral(user: CurrentUser, db: DbSession):
    return ReferralInfo(
        code=referrals_service.referral_link_code(user),
        credits_available=referrals_service.total_available_credit(db, user.id),
    )
