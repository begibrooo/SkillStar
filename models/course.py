from datetime import datetime
from sqlalchemy import BigInteger, String, Text, Boolean, Integer, DateTime
from sqlalchemy.orm import Mapped, mapped_column, relationship
from sqlalchemy.ext.hybrid import hybrid_property
from db.base import Base
from typing import List
from enum import Enum

class CourseStatus(str, Enum):
    DRAFT = "DRAFT"
    PUBLISHED = "PUBLISHED"
    ARCHIVED = "ARCHIVED"

class Course(Base):
    __tablename__ = "courses"

    id: Mapped[int] = mapped_column(BigInteger, primary_key=True, autoincrement=True)
    title: Mapped[str] = mapped_column(String(200), nullable=False)
    description: Mapped[str] = mapped_column(Text, nullable=False)
    image_ref: Mapped[str | None] = mapped_column(String(300), nullable=True)
    
    # Store price in UZS safely as an integer (e.g. 100000 UZS)
    price: Mapped[int] = mapped_column(Integer, default=0, nullable=False)
    is_free: Mapped[bool] = mapped_column(Boolean, default=True, nullable=False)
    
    status: Mapped[str] = mapped_column(String(50), default="DRAFT", nullable=False)
    
    created_at: Mapped[datetime] = mapped_column(DateTime, default=datetime.utcnow, nullable=False)
    updated_at: Mapped[datetime] = mapped_column(
        DateTime, 
        default=datetime.utcnow, 
        onupdate=datetime.utcnow, 
        nullable=False
    )

    # Relationship to lessons, ordering by lesson_order
    lessons: Mapped[List["Lesson"]] = relationship(
        "Lesson",
        back_populates="course",
        cascade="all, delete-orphan",
        order_by="Lesson.lesson_order"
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
        return f"<Course id={self.id} title={self.title} price={self.price} is_free={self.is_free} status={self.status}>"
