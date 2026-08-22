from sqlalchemy import select, func
from sqlalchemy.ext.asyncio import AsyncSession
from models.referral import Referral
from models.transaction import BalanceTransaction, TransactionType

class ReferralRepository:
    def __init__(self, db_session: AsyncSession):
        self.session = db_session

    async def get_by_referred_id(self, referred_id: int) -> Referral | None:
        """Fetch the referral relationship for a referred student."""
        result = await self.session.execute(
            select(Referral).where(Referral.referred_id == referred_id)
        )
        return result.scalar_one_or_none()

    async def create(self, referrer_id: int, referred_id: int) -> Referral:
        """Create and save a new referral relationship."""
        referral = Referral(referrer_id=referrer_id, referred_id=referred_id)
        self.session.add(referral)
        await self.session.commit()
        await self.session.refresh(referral)
        return referral

    async def get_referral_count(self, referrer_id: int) -> int:
        """Count the number of students invited by a referrer."""
        result = await self.session.execute(
            select(func.count(Referral.id)).where(Referral.referrer_id == referrer_id)
        )
        return result.scalar() or 0

    async def get_referral_rewards(self, referrer_id: int) -> int:
        """Sum the total referral reward amount earned by a referrer."""
        result = await self.session.execute(
            select(func.sum(BalanceTransaction.amount)).where(
                BalanceTransaction.student_id == referrer_id,
                BalanceTransaction.transaction_type == TransactionType.REFERRAL_REWARD
            )
        )
        return result.scalar() or 0
