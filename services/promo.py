from sqlalchemy import select
from sqlalchemy.ext.asyncio import AsyncSession
from models.promo import PromoCode, PromoCodeUsage, PromoType
from models.student import Student
from models.course import Course
from models.enrollment import Enrollment, AccessType, EnrollmentStatus
from models.transaction import BalanceTransaction, TransactionType
from datetime import datetime

class PromoService:
    def __init__(self, session: AsyncSession):
        self.session = session

    async def create_promo_code(self, code: str, promo_type: str, value: int, max_uses: int | None = None, expires_at: datetime | None = None) -> PromoCode:
        # Code should always be uppercase and stripped
        code_upper = code.strip().upper()
        promo = PromoCode(
            code=code_upper,
            promo_type=PromoType(promo_type),
            value=value,
            max_uses=max_uses,
            expires_at=expires_at,
            is_active=True
        )
        self.session.add(promo)
        await self.session.commit()
        return promo

    async def list_promo_codes_paginated(self, page: int, page_size: int = 5) -> tuple[list[PromoCode], int]:
        offset = (page - 1) * page_size
        
        # Get count
        from sqlalchemy import func
        count_res = await self.session.execute(select(func.count(PromoCode.id)))
        total_count = count_res.scalar() or 0
        
        result = await self.session.execute(
            select(PromoCode)
            .order_by(PromoCode.created_at.desc())
            .offset(offset)
            .limit(page_size)
        )
        return list(result.scalars().all()), total_count

    async def toggle_promo_status(self, promo_id: int) -> PromoCode | None:
        promo = await self.session.get(PromoCode, promo_id)
        if promo:
            promo.is_active = not promo.is_active
            await self.session.commit()
            return promo
        return None

    async def delete_promo_code(self, promo_id: int) -> bool:
        promo = await self.session.get(PromoCode, promo_id)
        if promo:
            await self.session.delete(promo)
            await self.session.commit()
            return True
        return False

    async def check_promo_code(self, code: str, student_id: int) -> tuple[bool, str, PromoCode | None]:
        """
        Verify if promo code is valid for the student.
        Returns (is_valid, error_or_success_message, promo_code_object)
        """
        code_upper = code.strip().upper()
        
        # Fetch promo code
        result = await self.session.execute(
            select(PromoCode).where(PromoCode.code == code_upper)
        )
        promo = result.scalar_one_or_none()
        
        if not promo:
            return False, "❌ Promo-kod topilmadi.", None
            
        if not promo.is_active:
            return False, "❌ Ushbu promo-kod faol emas.", None
            
        if promo.expires_at and promo.expires_at < datetime.utcnow():
            return False, "❌ Promo-kod muddati tugagan.", None
            
        if promo.max_uses is not None and promo.uses_count >= promo.max_uses:
            return False, "❌ Ushbu promo-kodning foydalanish soni tugagan.", None
            
        # Check if student already used it
        usage_res = await self.session.execute(
            select(PromoCodeUsage).where(
                PromoCodeUsage.student_id == student_id,
                PromoCodeUsage.promo_code_id == promo.id
            )
        )
        if usage_res.scalar_one_or_none():
            return False, "❌ Siz ushbu promo-koddan allaqachon foydalangansiz.", None
            
        return True, "Valid", promo

    async def apply_promo_code(self, code: str, student_id: int) -> tuple[bool, str]:
        """
        Apply promo code to a student.
        """
        is_valid, msg, promo = await self.check_promo_code(code, student_id)
        if not is_valid or not promo:
            return False, msg
            
        student = await self.session.get(Student, student_id)
        if not student:
            return False, "❌ Talaba topilmadi."

        # Apply based on type
        if promo.promo_type == PromoType.BALANCE:
            # 1. Update student balance
            student.balance += promo.value
            
            # 2. Log transaction
            transaction = BalanceTransaction(
                student_id=student_id,
                amount=promo.value,
                transaction_type=TransactionType.DEPOSIT,
                description=f"Promo-kod: {promo.code}"
            )
            self.session.add(transaction)
            msg = f"🎉 Promo-kod muvaffaqiyatli qo'llanildi! Balansingizga {promo.value} so'm qo'shildi."
            
        elif promo.promo_type == PromoType.COURSE:
            # Check if course exists
            course = await self.session.get(Course, promo.value)
            if not course:
                return False, "❌ Ushbu promo-kodga biriktirilgan kurs topilmadi."
                
            # Check if student already enrolled
            enroll_res = await self.session.execute(
                select(Enrollment).where(
                    Enrollment.student_id == student_id,
                    Enrollment.course_id == promo.value
                )
            )
            existing_enroll = enroll_res.scalar_one_or_none()
            if existing_enroll:
                return False, "❌ Siz ushbu kursga allaqachon a'zo bo'lgansiz."
                
            # Create enrollment
            enroll = Enrollment(
                student_id=student_id,
                course_id=promo.value,
                access_type=AccessType.PURCHASED,
                status=EnrollmentStatus.ACTIVE,
                is_active=True
            )
            self.session.add(enroll)
            msg = f"🎉 Promo-kod muvaffaqiyatli qo'llanildi! Siz '{course.title}' kursiga a'zo bo'ldingiz."

        # Record usage and increment count
        usage = PromoCodeUsage(student_id=student_id, promo_code_id=promo.id)
        self.session.add(usage)
        
        promo.uses_count += 1
        
        await self.session.commit()
        return True, msg
