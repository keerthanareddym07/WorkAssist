"""Database initialization and idempotent demo data seeding."""

from datetime import datetime, timedelta, timezone

from sqlalchemy.orm import Session

import app.models  # noqa: F401 - ensures all ORM models are registered on Base.metadata
from app.core.security import hash_password
from app.database import Base, SessionLocal, engine
from app.models.conversation import Conversation
from app.models.enums import (
    MessageSender,
    TicketCategory,
    TicketPriority,
    TicketStatus,
    UserRole,
)
from app.models.message import Message
from app.models.ticket import Ticket
from app.models.ticket_note import TicketNote
from app.models.user import User


def create_tables() -> None:
    """Create all SQLite tables defined in SQLAlchemy metadata."""
    Base.metadata.create_all(bind=engine)


def seed_demo_data(db: Session) -> None:
    """Insert preconfigured demo accounts, sample tickets, and notes if DB is empty."""
    existing_user = db.query(User).first()
    if existing_user is not None:
        return

    now = datetime.now(timezone.utc)

    # 1. Demo Users (Employees & Administrators)
    alex = User(
        full_name="Alex Rivera",
        email="alex.employee@workassist.com",
        password_hash=hash_password("Employee@123"),
        role=UserRole.EMPLOYEE.value,
        department="Software Engineering",
        is_active=True,
    )
    sarah = User(
        full_name="Sarah Chen",
        email="sarah.employee@workassist.com",
        password_hash=hash_password("Employee@123"),
        role=UserRole.EMPLOYEE.value,
        department="Finance",
        is_active=True,
    )
    admin_priya = User(
        full_name="Priya Sharma",
        email="admin@workassist.com",
        password_hash=hash_password("Admin@123"),
        role=UserRole.ADMIN.value,
        department="IT Operations",
        is_active=True,
    )
    admin_marcus = User(
        full_name="Marcus Vance",
        email="support@workassist.com",
        password_hash=hash_password("Admin@123"),
        role=UserRole.ADMIN.value,
        department="Network & Security",
        is_active=True,
    )

    db.add_all([alex, sarah, admin_priya, admin_marcus])
    db.flush()

    # 2. Sample Conversation for Sarah (history reference)
    conv_sarah = Conversation(
        employee_id=sarah.id,
        title="Excel Payroll Macro Crash",
        created_at=now - timedelta(days=3),
        updated_at=now - timedelta(days=3),
    )
    db.add(conv_sarah)
    db.flush()

    db.add_all(
        [
            Message(
                conversation_id=conv_sarah.id,
                sender=MessageSender.USER.value,
                content="My Excel crashes whenever I run the monthly payroll macro.",
                created_at=now - timedelta(days=3),
            ),
            Message(
                conversation_id=conv_sarah.id,
                sender=MessageSender.ASSISTANT.value,
                content="Let's get that looked at. Please confirm if you'd like me to open a Software support ticket for the Finance macro add-in.",
                created_at=now - timedelta(days=3, minutes=-1),
            ),
        ]
    )

    # 3. Sample Tickets spanning categories, priorities, statuses, and recent dates
    tickets = [
        Ticket(
            ticket_code="WA-1001",
            employee_id=alex.id,
            assigned_admin_id=admin_marcus.id,
            title="VPN client fails to authenticate on remote network",
            description="Corporate Cisco AnyConnect returns certificate timeout when connecting from home.",
            category=TicketCategory.NETWORK.value,
            priority=TicketPriority.HIGH.value,
            status=TicketStatus.RESOLVED.value,
            created_at=now - timedelta(days=6),
            updated_at=now - timedelta(days=5),
        ),
        Ticket(
            ticket_code="WA-1002",
            employee_id=alex.id,
            assigned_admin_id=admin_priya.id,
            title="Request USB-C dual display dock for workstation",
            description="Need a compatible USB-C docking station for dual 1080p monitors at desk B-14.",
            category=TicketCategory.HARDWARE.value,
            priority=TicketPriority.LOW.value,
            status=TicketStatus.PENDING.value,
            created_at=now - timedelta(days=4),
            updated_at=now - timedelta(days=3),
        ),
        Ticket(
            ticket_code="WA-1003",
            employee_id=sarah.id,
            assigned_admin_id=admin_priya.id,
            conversation_id=conv_sarah.id,
            title="Excel payroll macro crashes on Office 365 update",
            description="After yesterday's Office update, opening Q4_Payroll.xlsm freezes and closes Excel.",
            category=TicketCategory.SOFTWARE.value,
            priority=TicketPriority.CRITICAL.value,
            status=TicketStatus.IN_PROGRESS.value,
            created_at=now - timedelta(days=3),
            updated_at=now - timedelta(days=1),
        ),
        Ticket(
            ticket_code="WA-1004",
            employee_id=sarah.id,
            assigned_admin_id=None,
            title="Shared Finance inbox permissions missing",
            description="Unable to view invoices@workassist.com shared mailbox in Outlook desktop.",
            category=TicketCategory.EMAIL.value,
            priority=TicketPriority.MEDIUM.value,
            status=TicketStatus.OPEN.value,
            created_at=now - timedelta(days=2),
            updated_at=now - timedelta(days=2),
        ),
        Ticket(
            ticket_code="WA-1005",
            employee_id=alex.id,
            assigned_admin_id=admin_marcus.id,
            title="GitHub Enterprise SSO access request",
            description="Need repository write access for the WorkAssist internal engineering group.",
            category=TicketCategory.ACCOUNT_AND_ACCESS.value,
            priority=TicketPriority.MEDIUM.value,
            status=TicketStatus.OPEN.value,
            created_at=now - timedelta(days=1),
            updated_at=now - timedelta(days=1),
        ),
    ]
    db.add_all(tickets)
    db.flush()

    # 4. Sample Internal Admin Notes
    notes = [
        TicketNote(
            ticket_id=tickets[0].id,
            author_id=admin_marcus.id,
            note="Renewed employee VPN device certificate and verified handshake.",
            is_internal=True,
            created_at=now - timedelta(days=5),
        ),
        TicketNote(
            ticket_id=tickets[2].id,
            author_id=admin_priya.id,
            note="Escalated to Office 365 Trust Center settings; testing macro signing fix.",
            is_internal=True,
            created_at=now - timedelta(days=1),
        ),
    ]
    db.add_all(notes)
    db.commit()


def init_db() -> None:
    """Create tables and seed initial demo data safely."""
    create_tables()
    db = SessionLocal()
    try:
        seed_demo_data(db)
    finally:
        db.close()


if __name__ == "__main__":
    init_db()
    print("WorkAssist SQLite database initialized and demo data seeded successfully.")
