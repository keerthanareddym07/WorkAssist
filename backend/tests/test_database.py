"""Database schema, relationships, foreign keys, and seeding tests."""

import sys
from pathlib import Path

import pytest
from sqlalchemy import create_engine, event, inspect
from sqlalchemy.exc import IntegrityError
from sqlalchemy.orm import sessionmaker

BACKEND_DIR = Path(__file__).resolve().parents[1]
if str(BACKEND_DIR) not in sys.path:
    sys.path.insert(0, str(BACKEND_DIR))

from app.core.security import verify_password  # noqa: E402
from app.database import Base  # noqa: E402
from app.init_db import seed_demo_data  # noqa: E402
from app.models import (  # noqa: E402
    Conversation,
    Message,
    Ticket,
    TicketCategory,
    TicketNote,
    TicketPriority,
    TicketStatus,
    User,
    UserRole,
)


@pytest.fixture()
def db_session(tmp_path):
    """Create an isolated temporary SQLite database per test."""
    db_file = tmp_path / "test_workassist.db"
    test_engine = create_engine(
        f"sqlite:///{db_file.as_posix()}",
        connect_args={"check_same_thread": False},
    )

    @event.listens_for(test_engine, "connect")
    def _set_fk(dbapi_conn, _record):
        cursor = dbapi_conn.cursor()
        cursor.execute("PRAGMA foreign_keys=ON")
        cursor.close()

    Base.metadata.create_all(bind=test_engine)
    TestingSession = sessionmaker(autocommit=False, autoflush=False, bind=test_engine)
    session = TestingSession()
    try:
        yield session, test_engine
    finally:
        session.close()
        test_engine.dispose()


def test_all_five_tables_created(db_session):
    """Verify all required tables are created in SQLite."""
    _session, test_engine = db_session
    table_names = set(inspect(test_engine).get_table_names())
    assert {"users", "tickets", "conversations", "messages", "ticket_notes"}.issubset(
        table_names
    )


def test_foreign_keys_enforced(db_session):
    """Verify SQLite rejects orphan tickets referencing a missing user."""
    session, _engine = db_session
    orphan_ticket = Ticket(
        ticket_code="WA-9999",
        employee_id=99999,
        title="Orphan ticket",
        description="Should fail due to missing employee_id foreign key",
        category=TicketCategory.OTHER.value,
        priority=TicketPriority.LOW.value,
        status=TicketStatus.OPEN.value,
    )
    session.add(orphan_ticket)
    with pytest.raises(IntegrityError):
        session.commit()
    session.rollback()


def test_demo_seed_is_idempotent_and_relationships_work(db_session):
    """Verify seed_demo_data populates all models and does not duplicate on re-run."""
    session, _engine = db_session

    seed_demo_data(session)
    seed_demo_data(session)  # Running a second time must be a no-op

    users = session.query(User).all()
    tickets = session.query(Ticket).all()
    conversations = session.query(Conversation).all()
    messages = session.query(Message).all()
    notes = session.query(TicketNote).all()

    assert len(users) == 4
    assert len(tickets) == 5
    assert len(conversations) == 1
    assert len(messages) == 2
    assert len(notes) == 2

    alex = session.query(User).filter(User.email == "alex.employee@workassist.com").one()
    admin = session.query(User).filter(User.email == "admin@workassist.com").one()

    assert alex.role == UserRole.EMPLOYEE.value
    assert admin.role == UserRole.ADMIN.value
    assert verify_password("Employee@123", alex.password_hash)
    assert verify_password("Admin@123", admin.password_hash)
    assert len(alex.tickets) == 3
    assert any(t.assigned_admin_id == admin.id for t in tickets)
