"""SQLAlchemy ORM model for messages inside an AI support conversation."""

from datetime import datetime, timezone

from sqlalchemy import Boolean, DateTime, ForeignKey, Integer, String, Text
from sqlalchemy.orm import Mapped, mapped_column, relationship

from app.database import Base
from app.models.enums import MessageSender


def _utc_now() -> datetime:
    return datetime.now(timezone.utc)


class Message(Base):
    """Represents a single user or AI assistant message in a conversation."""

    __tablename__ = "messages"

    id: Mapped[int] = mapped_column(Integer, primary_key=True, index=True)
    conversation_id: Mapped[int] = mapped_column(
        Integer, ForeignKey("conversations.id", ondelete="CASCADE"), nullable=False, index=True
    )
    sender: Mapped[str] = mapped_column(
        String(20), default=MessageSender.USER.value, nullable=False
    )
    content: Mapped[str] = mapped_column(Text, nullable=False)
    used_memory: Mapped[bool] = mapped_column(Boolean, default=False, nullable=False)
    memory_summary: Mapped[str | None] = mapped_column(Text, nullable=True)
    suggested_ticket_json: Mapped[str | None] = mapped_column(Text, nullable=True)
    created_at: Mapped[datetime] = mapped_column(
        DateTime(timezone=True), default=_utc_now, nullable=False
    )

    conversation = relationship("Conversation", back_populates="messages")
