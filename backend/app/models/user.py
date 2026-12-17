"""SQLAlchemy ORM model for application users (employees and administrators)."""

from datetime import datetime, timezone

from sqlalchemy import Boolean, DateTime, Integer, String
from sqlalchemy.orm import Mapped, mapped_column, relationship

from app.database import Base
from app.models.enums import UserRole


def _utc_now() -> datetime:
    return datetime.now(timezone.utc)


class User(Base):
    """Represents an authenticated employee or administrator/support agent."""

    __tablename__ = "users"

    id: Mapped[int] = mapped_column(Integer, primary_key=True, index=True)
    full_name: Mapped[str] = mapped_column(String(120), nullable=False)
    email: Mapped[str] = mapped_column(String(255), unique=True, index=True, nullable=False)
    password_hash: Mapped[str] = mapped_column(String(255), nullable=False)
    role: Mapped[str] = mapped_column(String(32), default=UserRole.EMPLOYEE.value, nullable=False)
    department: Mapped[str | None] = mapped_column(String(100), nullable=True)
    is_active: Mapped[bool] = mapped_column(Boolean, default=True, nullable=False)
    created_at: Mapped[datetime] = mapped_column(
        DateTime(timezone=True), default=_utc_now, nullable=False
    )
    updated_at: Mapped[datetime] = mapped_column(
        DateTime(timezone=True), default=_utc_now, onupdate=_utc_now, nullable=False
    )

    tickets = relationship(
        "Ticket",
        back_populates="employee",
        foreign_keys="Ticket.employee_id",
        cascade="all, delete-orphan",
    )
    assigned_tickets = relationship(
        "Ticket",
        back_populates="assigned_admin",
        foreign_keys="Ticket.assigned_admin_id",
    )
    conversations = relationship(
        "Conversation",
        back_populates="employee",
        cascade="all, delete-orphan",
    )
    ticket_notes = relationship(
        "TicketNote",
        back_populates="author",
        cascade="all, delete-orphan",
    )
