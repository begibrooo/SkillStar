from sqlalchemy import select
from models.student import Student
from repositories.referral import ReferralRepository
from repositories.student import StudentRepository
from config.settings import settings

class ReferralService:
    def __init__(self, referral_repo: ReferralRepository, student_repo: StudentRepository):
        self.referral_repo = referral_repo
        self.student_repo = student_repo

    async def assign_referrer(self, student_id: int, referral_code: str) -> bool:
        """
        Assign a referrer to a student using a referral code.
        Returns True if successful, False otherwise.
        """
        if not referral_code:
            return False

        # 1. Find the referrer student by referral code
        referrer = await self.student_repo.get_by_referral_code(referral_code)
        if not referrer:
            return False

        # 2. Prevent self-referral
        if referrer.id == student_id:
            return False

        # 3. Check if referred student already has a referrer (one student -> max one referrer)
        existing = await self.referral_repo.get_by_referred_id(student_id)
        if existing:
            return False

        # 4. Create the referral relationship
        await self.referral_repo.create(referrer_id=referrer.id, referred_id=student_id)
        return True

    async def get_referral_stats(self, student: Student, bot_username: str) -> dict:
        """Get referral statistics for a student."""
        count = await self.referral_repo.get_referral_count(student.id)
        rewards = await self.referral_repo.get_referral_rewards(student.id)
        link = f"https://t.me/{bot_username}?start=ref_{student.referral_code}"
        return {
            "referral_count": count,
            "rewards_earned": rewards,
            "referral_code": student.referral_code,
            "referral_link": link
        }
