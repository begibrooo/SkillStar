from sqlalchemy import select
from sqlalchemy.ext.asyncio import AsyncSession
from models.student import Student

class StudentRepository:
    def __init__(self, db_session: AsyncSession):
        self.session = db_session

    async def get_by_id(self, student_id: int) -> Student | None:
        """Fetch a student by their database ID."""
        result = await self.session.execute(
            select(Student).where(Student.id == student_id)
        )
        return result.scalar_one_or_none()

    async def get_by_telegram_id(self, telegram_id: int) -> Student | None:
        """Fetch a student by their telegram user ID."""
        result = await self.session.execute(
            select(Student).where(Student.telegram_id == telegram_id)
        )
        return result.scalar_one_or_none()

    async def get_by_referral_code(self, referral_code: str) -> Student | None:
        """Fetch a student by their unique referral code."""
        result = await self.session.execute(
            select(Student).where(Student.referral_code == referral_code.strip().upper())
        )
        return result.scalar_one_or_none()

    async def create(self, student_data: dict) -> Student:
        """Create and save a new student in the database."""
        student = Student(**student_data)
        self.session.add(student)
        await self.session.flush()
        return student

    async def update(self, student: Student, update_data: dict) -> Student:
        """Update fields for a student and save changes."""
        for key, value in update_data.items():
            if hasattr(student, key):
                setattr(student, key, value)
        await self.session.flush()
        return student
