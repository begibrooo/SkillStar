import enum
from datetime import datetime
from sqlalchemy import BigInteger, String, Text, DateTime, ForeignKey, CheckConstraint
from sqlalchemy.orm import Mapped, mapped_column
from db.base import Base

class TransactionType(str, enum.Enum):
    DEPOSIT = "DEPOSIT"
    COURSE_PURCHASE = "COURSE_PURCHASE"
    REFERRAL_REWARD = "REFERRAL_REWARD"

class BalanceTransaction(Base):
    __tablename__ = "balance_transactions"
    __table_args__ = (
        CheckConstraint("amount != 0", name="check_transaction_amount_nonzero"),
    )

    id: Mapped[int] = mapped_column(BigInteger, primary_key=True, autoincrement=True)
    student_id: Mapped[int] = mapped_column(
        BigInteger, 
        ForeignKey("students.id", ondelete="CASCADE"), 
        nullable=False,
        index=True
    )
    amount: Mapped[int] = mapped_column(BigInteger, nullable=False)  # positive or negative change in UZS
    transaction_type: Mapped[TransactionType] = mapped_column(String(50), nullable=False)
    description: Mapped[str] = mapped_column(Text, nullable=False)
    
    created_at: Mapped[datetime] = mapped_column(DateTime, default=datetime.utcnow, nullable=False)
    payment_id: Mapped[int | None] = mapped_column(
        BigInteger,
        ForeignKey("payment_requests.id", ondelete="SET NULL"),
        nullable=True,
        unique=True
    )
    purchase_id: Mapped[int | None] = mapped_column(
        BigInteger,
        ForeignKey("course_purchases.id", ondelete="SET NULL"),
        nullable=True,
        unique=True
    )

    def __repr__(self) -> str:
        return f"<BalanceTransaction id={self.id} student_id={self.student_id} amount={self.amount} type={self.transaction_type} payment_id={self.payment_id} purchase_id={self.purchase_id}>"
