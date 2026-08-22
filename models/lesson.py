from datetime import datetime
from typing import Optional
from sqlalchemy import BigInteger, String, Text, Boolean, Integer, DateTime, ForeignKey, UniqueConstraint
from sqlalchemy.orm import Mapped, mapped_column, relationship
from sqlalchemy.ext.hybrid import hybrid_property
from db.base import Base
from enum import Enum

class LessonStatus(str, Enum):
    DRAFT = "DRAFT"
    PUBLISHED = "PUBLISHED"

class Lesson(Base):
    __tablename__ = "lessons"

    id: Mapped[int] = mapped_column(BigInteger, primary_key=True, autoincrement=True)
    course_id: Mapped[int] = mapped_column(
        BigInteger, 
        ForeignKey("courses.id", ondelete="CASCADE"), 
        nullable=False,
        index=True
    )
    title: Mapped[str] = mapped_column(String(200), nullable=False)
    description: Mapped[str | None] = mapped_column(Text, nullable=True)
    content_type: Mapped[str] = mapped_column(String(50), default="text", nullable=False)  # text, video, image, document
    content_ref: Mapped[str] = mapped_column(Text, nullable=False)  # holds telegram message/text/URL
    lesson_order: Mapped[int] = mapped_column(Integer, nullable=False)
    
    status: Mapped[str] = mapped_column(String(50), default="PUBLISHED", nullable=False)

    content_reference_id: Mapped[int | None] = mapped_column(
        BigInteger,
        ForeignKey("content_references.id", ondelete="SET NULL"),
        nullable=True,
        index=True
    )

    created_at: Mapped[datetime] = mapped_column(DateTime, default=datetime.utcnow, nullable=False)
    updated_at: Mapped[datetime] = mapped_column(
        DateTime, 
        default=datetime.utcnow, 
        onupdate=datetime.utcnow, 
        nullable=False
    )

    # Relationship back to the course
    course: Mapped["Course"] = relationship("Course", back_populates="lessons")
    content_reference: Mapped[Optional["ContentReference"]] = relationship("ContentReference")
    content_blocks: Mapped[list["ContentBlock"]] = relationship(
        "ContentBlock",
        cascade="all, delete-orphan",
        order_by="ContentBlock.block_order",
        lazy="selectin"
    )

    # Content source tracking (MANUAL or TELEGRAM)
    content_source: Mapped[str] = mapped_column(String(50), default="MANUAL", nullable=False)

    __table_args__ = (
        UniqueConstraint("course_id", "lesson_order", name="uq_course_lesson_order"),
    )

    @hybrid_property
    def is_published(self) -> bool:
        return self.status == "PUBLISHED"

    @is_published.setter
    def is_published(self, value: bool):
        if value:
            self.status = "PUBLISHED"
        else:
            if self.status == "PUBLISHED":
                self.status = "DRAFT"

    @is_published.expression
    def is_published(cls):
        return cls.status == "PUBLISHED"

    def __repr__(self) -> str:
        return f"<Lesson id={self.id} course_id={self.course_id} title={self.title} order={self.lesson_order} status={self.status}>"
