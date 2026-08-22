from datetime import datetime, timezone
from sqlalchemy import select, desc
from sqlalchemy.ext.asyncio import AsyncSession
from models.student import Student
from models.transaction import BalanceTransaction, TransactionType
from models.payment import PaymentRequest, PaymentStatus

class BalanceRepository:
    def __init__(self, db_session: AsyncSession):
        self.session = db_session

    async def get_student(self, student_id: int, lock: bool = False) -> Student | None:
        """Fetch student details by ID."""
        stmt = select(Student).where(Student.id == student_id)
        if lock:
            stmt = stmt.with_for_update()
        result = await self.session.execute(stmt)
        return result.scalar_one_or_none()

    async def get_payment_request(self, payment_id: int, lock: bool = False) -> PaymentRequest | None:
        """Fetch payment request by ID."""
        stmt = select(PaymentRequest).where(PaymentRequest.id == payment_id)
        if lock:
            stmt = stmt.with_for_update()
        result = await self.session.execute(stmt)
        return result.scalar_one_or_none()

    async def get_pending_payment(self, student_id: int) -> PaymentRequest | None:
        """Fetch active pending payment request for the student."""
        result = await self.session.execute(
            select(PaymentRequest).where(
                PaymentRequest.student_id == student_id,
                PaymentRequest.status == PaymentStatus.PENDING
            )
        )
        return result.scalar_one_or_none()

    async def create_payment_request(self, student_id: int, amount: int, screenshot_ref: str) -> PaymentRequest:
        """Create a new payment request in PENDING state."""
        payment = PaymentRequest(
            student_id=student_id,
            amount=amount,
            screenshot_ref=screenshot_ref,
            status=PaymentStatus.PENDING
        )
        self.session.add(payment)
        await self.session.flush()
        return payment

    async def update_payment_status(
        self, 
        payment_id: int, 
        status: PaymentStatus, 
        admin_tg_id: int,
        rejection_reason: str | None = None
    ) -> PaymentRequest | None:
        """Update payment request status details."""
        payment = await self.get_payment_request(payment_id)
        if not payment:
            return None
        payment.status = status
        payment.reviewed_at = datetime.now(timezone.utc)
        payment.reviewed_by = admin_tg_id
        if rejection_reason:
            payment.rejection_reason = rejection_reason
        await self.session.flush()
        return payment

    async def credit_student_balance(self, student_id: int, amount: int) -> bool:
        """Increase student balance record."""
        student = await self.get_student(student_id)
        if not student:
            return False
        student.balance += amount
        await self.session.flush()
        return True

    async def create_transaction(
        self, 
        student_id: int, 
        amount: int, 
        tx_type: TransactionType, 
        description: str,
        payment_id: int | None = None,
        purchase_id: int | None = None
    ) -> BalanceTransaction:
        """Create transaction log history."""
        tx = BalanceTransaction(
            student_id=student_id,
            amount=amount,
            transaction_type=tx_type,
            description=description,
            payment_id=payment_id,
            purchase_id=purchase_id
        )
        self.session.add(tx)
        await self.session.flush()
        return tx

    async def get_transaction_history(self, student_id: int, limit: int = 10) -> list[BalanceTransaction]:
        """Fetch latest transaction records of student."""
        result = await self.session.execute(
            select(BalanceTransaction)
            .where(BalanceTransaction.student_id == student_id)
            .order_by(desc(BalanceTransaction.created_at))
            .limit(limit)
        )
        return list(result.scalars().all())
