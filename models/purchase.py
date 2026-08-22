import enum
from datetime import datetime
from sqlalchemy import BigInteger, String, DateTime, ForeignKey, UniqueConstraint, CheckConstraint
from sqlalchemy.orm import Mapped, mapped_column
from db.base import Base

class PurchaseStatus(str, enum.Enum):
    PENDING = "PENDING"
    COMPLETED = "COMPLETED"
    CANCELLED = "CANCELLED"

class CoursePurchase(Base):
    __tablename__ = "course_purchases"
    __table_args__ = (
        UniqueConstraint("student_id", "course_id", name="uq_course_purchases_student_course"),
        CheckConstraint("amount >= 0", name="check_purchase_amount_nonnegative"),
    )

    id: Mapped[int] = mapped_column(BigInteger, primary_key=True, autoincrement=True)
    student_id: Mapped[int] = mapped_column(
        BigInteger, 
        ForeignKey("students.id", ondelete="CASCADE"), 
        nullable=False,
        index=True
    )
    course_id: Mapped[int] = mapped_column(
        BigInteger, 
        ForeignKey("courses.id", ondelete="CASCADE"), 
        nullable=False,
        index=True
    )
    amount: Mapped[int] = mapped_column(BigInteger, nullable=False)  # Actual amount paid
    status: Mapped[PurchaseStatus] = mapped_column(
        String(50), 
        default=PurchaseStatus.PENDING, 
        nullable=False
    )
    
    created_at: Mapped[datetime] = mapped_column(DateTime, default=datetime.utcnow, nullable=False)
    completed_at: Mapped[datetime | None] = mapped_column(DateTime, nullable=True)

    def __repr__(self) -> str:
        return f"<CoursePurchase id={self.id} student_id={self.student_id} course_id={self.course_id} amount={self.amount} status={self.status}>"
