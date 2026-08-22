from datetime import datetime
from sqlalchemy import BigInteger, ForeignKey, DateTime, CheckConstraint
from sqlalchemy.orm import Mapped, mapped_column
from db.base import Base

class Referral(Base):
    __tablename__ = "referrals"
    __table_args__ = (
        CheckConstraint("referrer_id != referred_id", name="check_referrer_not_self"),
    )

    id: Mapped[int] = mapped_column(BigInteger, primary_key=True, autoincrement=True)
    referrer_id: Mapped[int] = mapped_column(
        BigInteger, 
        ForeignKey("students.id", ondelete="CASCADE"), 
        nullable=False,
        index=True
    )
    referred_id: Mapped[int] = mapped_column(
        BigInteger, 
        ForeignKey("students.id", ondelete="CASCADE"), 
        unique=True, 
        nullable=False,
        index=True
    )
    created_at: Mapped[datetime] = mapped_column(DateTime, default=datetime.utcnow, nullable=False)
