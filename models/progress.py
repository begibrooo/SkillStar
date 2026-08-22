from datetime import datetime
from sqlalchemy import BigInteger, Boolean, DateTime, ForeignKey, UniqueConstraint
from sqlalchemy.orm import Mapped, mapped_column, relationship
from db.base import Base

class LearningProgress(Base):
    __tablename__ = "learning_progress"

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
    lesson_id: Mapped[int] = mapped_column(
        BigInteger, 
        ForeignKey("lessons.id", ondelete="CASCADE"), 
        nullable=False,
        index=True
    )
    
    completed: Mapped[bool] = mapped_column(Boolean, default=True, nullable=False)
    completed_at: Mapped[datetime | None] = mapped_column(DateTime, default=datetime.utcnow, nullable=True)
    
    created_at: Mapped[datetime] = mapped_column(DateTime, default=datetime.utcnow, nullable=False)
    updated_at: Mapped[datetime] = mapped_column(
        DateTime, 
        default=datetime.utcnow, 
        onupdate=datetime.utcnow, 
        nullable=False
    )

    __table_args__ = (
        UniqueConstraint("student_id", "lesson_id", name="uq_student_lesson_progress"),
    )

    def __repr__(self) -> str:
        return f"<LearningProgress id={self.id} student_id={self.student_id} lesson_id={self.lesson_id} completed={self.completed}>"
