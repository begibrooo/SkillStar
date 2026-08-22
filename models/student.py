import enum
import uuid
from datetime import datetime
from sqlalchemy import BigInteger, String, DateTime, Enum
from sqlalchemy.orm import Mapped, mapped_column
from db.base import Base

def generate_referral_code() -> str:
    return uuid.uuid4().hex[:8].upper()

class UserRole(str, enum.Enum):
    STUDENT = "student"
    ADMIN = "admin"

class UserStatus(str, enum.Enum):
    ACTIVE = "active"
    BANNED = "banned"

class Student(Base):
    __tablename__ = "students"

    id: Mapped[int] = mapped_column(BigInteger, primary_key=True, autoincrement=True)
    telegram_id: Mapped[int] = mapped_column(BigInteger, unique=True, index=True, nullable=False)
    username: Mapped[str | None] = mapped_column(String(100), nullable=True)
    first_name: Mapped[str] = mapped_column(String(150), nullable=False)
    last_name: Mapped[str | None] = mapped_column(String(150), nullable=True)
    
    referral_code: Mapped[str] = mapped_column(
        String(50), 
        unique=True, 
        index=True, 
        nullable=False, 
        default=generate_referral_code
    )
    
    role: Mapped[UserRole] = mapped_column(
        Enum(UserRole, native_enum=False, length=50), 
        default=UserRole.STUDENT, 
        nullable=False
    )
    status: Mapped[UserStatus] = mapped_column(
        Enum(UserStatus, native_enum=False, length=50), 
        default=UserStatus.ACTIVE, 
        nullable=False
    )
    balance: Mapped[int] = mapped_column(
        BigInteger,
        default=0,
        nullable=False
    )
    
    created_at: Mapped[datetime] = mapped_column(DateTime, default=datetime.utcnow, nullable=False)
    updated_at: Mapped[datetime] = mapped_column(
        DateTime, 
        default=datetime.utcnow, 
        onupdate=datetime.utcnow, 
        nullable=False
    )
    last_active_at: Mapped[datetime | None] = mapped_column(DateTime, nullable=True, default=datetime.utcnow)

    def __repr__(self) -> str:
        return f"<Student id={self.id} telegram_id={self.telegram_id} username={self.username} role={self.role}>"
