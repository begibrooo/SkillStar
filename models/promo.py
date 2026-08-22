import enum
from datetime import datetime
from sqlalchemy import BigInteger, String, DateTime, ForeignKey, UniqueConstraint, Boolean, Integer, Enum
from sqlalchemy.orm import Mapped, mapped_column
from db.base import Base

class PromoType(str, enum.Enum):
    BALANCE = "BALANCE"
    COURSE = "COURSE"

class PromoCode(Base):
    __tablename__ = "promo_codes"

    id: Mapped[int] = mapped_column(BigInteger, primary_key=True, autoincrement=True)
    code: Mapped[str] = mapped_column(String(50), unique=True, index=True, nullable=False)
    promo_type: Mapped[PromoType] = mapped_column(
        Enum(PromoType, native_enum=False, length=50),
        nullable=False
    )
    value: Mapped[int] = mapped_column(BigInteger, nullable=False)  # Balance amount or course_id
    max_uses: Mapped[int | None] = mapped_column(Integer, nullable=True)
    uses_count: Mapped[int] = mapped_column(Integer, default=0, nullable=False)
    expires_at: Mapped[datetime | None] = mapped_column(DateTime, nullable=True)
    is_active: Mapped[bool] = mapped_column(Boolean, default=True, nullable=False)
    created_at: Mapped[datetime] = mapped_column(DateTime, default=datetime.utcnow, nullable=False)

    def __repr__(self) -> str:
        return f"<PromoCode id={self.id} code={self.code} type={self.promo_type} value={self.value}>"

class PromoCodeUsage(Base):
    __tablename__ = "promo_code_usages"
    __table_args__ = (
        UniqueConstraint("student_id", "promo_code_id", name="uq_student_promo_code"),
    )

    id: Mapped[int] = mapped_column(BigInteger, primary_key=True, autoincrement=True)
    student_id: Mapped[int] = mapped_column(
        BigInteger,
        ForeignKey("students.id", ondelete="CASCADE"),
        nullable=False,
        index=True
    )
    promo_code_id: Mapped[int] = mapped_column(
        BigInteger,
        ForeignKey("promo_codes.id", ondelete="CASCADE"),
        nullable=False,
        index=True
    )
    used_at: Mapped[datetime] = mapped_column(DateTime, default=datetime.utcnow, nullable=False)

    def __repr__(self) -> str:
        return f"<PromoCodeUsage id={self.id} student_id={self.student_id} promo_code_id={self.promo_code_id}>"
