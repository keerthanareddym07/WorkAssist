"""SQLAlchemy database engine, session factory, and base model class."""

from pathlib import Path
from typing import Generator

from sqlalchemy import create_engine, event
from sqlalchemy.engine import Engine
from sqlalchemy.orm import DeclarativeBase, Session, sessionmaker

from app.core.config import settings

BACKEND_DIR = Path(__file__).resolve().parents[1]


def _resolve_database_url(raw_url: str) -> str:
    """Ensure relative SQLite paths resolve consistently inside backend/."""
    if raw_url.startswith("sqlite:///./"):
        rel_path = raw_url.removeprefix("sqlite:///./")
        abs_path = (BACKEND_DIR / rel_path).resolve()
        return f"sqlite:///{abs_path.as_posix()}"
    return raw_url


SQLALCHEMY_DATABASE_URL = _resolve_database_url(settings.DATABASE_URL)

connect_args = (
    {"check_same_thread": False}
    if SQLALCHEMY_DATABASE_URL.startswith("sqlite")
    else {}
)

engine = create_engine(
    SQLALCHEMY_DATABASE_URL,
    connect_args=connect_args,
    echo=False,
)


@event.listens_for(Engine, "connect")
def _enable_sqlite_foreign_keys(dbapi_connection, _connection_record) -> None:
    """Enforce SQLite foreign key constraints on every connection."""
    if SQLALCHEMY_DATABASE_URL.startswith("sqlite"):
        cursor = dbapi_connection.cursor()
        cursor.execute("PRAGMA foreign_keys=ON")
        cursor.close()


SessionLocal = sessionmaker(autocommit=False, autoflush=False, bind=engine)


class Base(DeclarativeBase):
    """Shared declarative base for all SQLAlchemy ORM models."""


def get_db() -> Generator[Session, None, None]:
    """Yield a scoped SQLAlchemy session and always close it cleanly."""
    db = SessionLocal()
    try:
        yield db
    finally:
        db.close()
