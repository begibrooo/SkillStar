import enum
from datetime import datetime
from sqlalchemy import BigInteger, String, DateTime, ForeignKey, UniqueConstraint
from sqlalchemy.orm import Mapped, mapped_column, relationship
from db.base import Base

class AccessType(str, enum.Enum):
    FREE = "FREE"
    PURCHASED = "PURCHASED"

class EnrollmentStatus(str, enum.Enum):
    ACTIVE = "ACTIVE"
    EXPIRED = "EXPIRED"

class Enrollment(Base):
    __tablename__ = "enrollments"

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
    
    access_type: Mapped[AccessType] = mapped_column(
        String(50), 
        default=AccessType.FREE, 
        nullable=False
    )
    status: Mapped[EnrollmentStatus] = mapped_column(
        String(50), 
        default=EnrollmentStatus.ACTIVE, 
        nullable=False
    )
    
    created_at: Mapped[datetime] = mapped_column(DateTime, default=datetime.utcnow, nullable=False)
    updated_at: Mapped[datetime] = mapped_column(
        DateTime, 
        default=datetime.utcnow, 
        onupdate=datetime.utcnow, 
        nullable=False
    )
    last_accessed_at: Mapped[datetime | None] = mapped_column(DateTime, nullable=True)
    completed_at: Mapped[datetime | None] = mapped_column(DateTime, nullable=True)

    __table_args__ = (
        UniqueConstraint("student_id", "course_id", name="uq_student_course_enrollment"),
    )

    def __repr__(self) -> str:
        return f"<Enrollment id={self.id} student_id={self.student_id} course_id={self.course_id} type={self.access_type}>"
