import enum
from datetime import datetime
from sqlalchemy import BigInteger, String, Text, DateTime, Enum, ForeignKey, Integer
from sqlalchemy.orm import Mapped, mapped_column, relationship
from db.base import Base

class ContentType(str, enum.Enum):
    TEXT = "TEXT"
    TELEGRAM = "TELEGRAM"
    FILE = "FILE"
    VIDEO = "VIDEO"
    IMAGE = "IMAGE"
    AUDIO = "AUDIO"
    EXTERNAL = "EXTERNAL"


class ContentSource(str, enum.Enum):
    """Describes how the content was added to the system."""
    MANUAL = "MANUAL"
    TELEGRAM = "TELEGRAM"


class ContentReference(Base):
    __tablename__ = "content_references"

    id: Mapped[int] = mapped_column(BigInteger, primary_key=True, autoincrement=True)
    content_type: Mapped[ContentType] = mapped_column(
        Enum(ContentType, native_enum=False, length=50), 
        nullable=False,
        default=ContentType.TEXT
    )
    
    # Text content or external url or caption
    text_content: Mapped[str | None] = mapped_column(Text, nullable=True)
    
    # Telegram-specific reference metadata
    tg_chat_id: Mapped[str | None] = mapped_column(String(100), nullable=True)
    tg_message_id: Mapped[int | None] = mapped_column(BigInteger, nullable=True)
    
    # File reference (e.g. telegram file_id or local path)
    file_ref: Mapped[str | None] = mapped_column(Text, nullable=True)
    
    # Caption or optional title
    caption: Mapped[str | None] = mapped_column(String(200), nullable=True)
    
    # Content source tracking
    source: Mapped[str] = mapped_column(String(50), default="MANUAL", nullable=False)
    
    created_at: Mapped[datetime] = mapped_column(DateTime, default=datetime.utcnow, nullable=False)
    updated_at: Mapped[datetime] = mapped_column(
        DateTime, 
        default=datetime.utcnow, 
        onupdate=datetime.utcnow, 
        nullable=False
    )

    # Relationships can be back-populated if needed, or simply queried.
    def __repr__(self) -> str:
        return f"<ContentReference id={self.id} type={self.content_type}>"


class ContentBlock(Base):
    """
    A single content block within a lesson. Lessons can have multiple blocks
    delivered in sequence: text explanation, then image, then video, then document, etc.
    """
    __tablename__ = "content_blocks"

    id: Mapped[int] = mapped_column(BigInteger, primary_key=True, autoincrement=True)
    lesson_id: Mapped[int] = mapped_column(
        BigInteger,
        ForeignKey("lessons.id", ondelete="CASCADE"),
        nullable=False,
        index=True
    )
    block_order: Mapped[int] = mapped_column(Integer, nullable=False, default=1)
    
    # Block type: text, image, video, document, audio, code, link, telegram
    block_type: Mapped[str] = mapped_column(String(50), nullable=False, default="text")
    
    # Text content (for text, code, link block types)
    text_content: Mapped[str | None] = mapped_column(Text, nullable=True)
    
    # File reference (telegram file_id) for media blocks
    file_ref: Mapped[str | None] = mapped_column(Text, nullable=True)
    
    # Telegram-specific: for forwarded/copied content
    tg_chat_id: Mapped[str | None] = mapped_column(String(100), nullable=True)
    tg_message_id: Mapped[int | None] = mapped_column(BigInteger, nullable=True)
    
    # Optional caption for media blocks
    caption: Mapped[str | None] = mapped_column(Text, nullable=True)
    
    created_at: Mapped[datetime] = mapped_column(DateTime, default=datetime.utcnow, nullable=False)

    def __repr__(self) -> str:
        return f"<ContentBlock id={self.id} lesson_id={self.lesson_id} order={self.block_order} type={self.block_type}>"
