"""Business logic for support ticket CRUD, filtering, assignment, and notes."""

from datetime import datetime, timezone
from typing import Optional

from fastapi import HTTPException, status
from sqlalchemy import func, or_
from sqlalchemy.orm import Session, joinedload

from app.models.conversation import Conversation
from app.models.enums import TicketCategory, TicketPriority, TicketStatus, UserRole
from app.models.ticket import Ticket
from app.models.ticket_note import TicketNote
from app.models.user import User
from app.schemas.ticket import (
    TicketCreateRequest,
    TicketDetailResponse,
    TicketNoteCreateRequest,
    TicketNoteResponse,
    TicketResponse,
    TicketUpdateRequest,
)


def generate_next_ticket_code(db: Session) -> str:
    """Generate the next sequential human-friendly ticket code (e.g. WA-1006)."""
    max_id = db.query(func.max(Ticket.id)).scalar() or 0
    return f"WA-{1001 + max_id}"


def serialize_ticket(ticket: Ticket) -> TicketResponse:
    """Convert a Ticket ORM instance into a TicketResponse schema."""
    return TicketResponse(
        id=ticket.id,
        ticket_code=ticket.ticket_code,
        employee_id=ticket.employee_id,
        employee_name=ticket.employee.full_name if ticket.employee else None,
        employee_email=ticket.employee.email if ticket.employee else None,
        employee_department=ticket.employee.department if ticket.employee else None,
        assigned_admin_id=ticket.assigned_admin_id,
        assigned_admin_name=ticket.assigned_admin.full_name if ticket.assigned_admin else None,
        conversation_id=ticket.conversation_id,
        title=ticket.title,
        description=ticket.description,
        category=TicketCategory(ticket.category),
        priority=TicketPriority(ticket.priority),
        status=TicketStatus(ticket.status),
        created_at=ticket.created_at,
        updated_at=ticket.updated_at,
    )


def serialize_note(note: TicketNote) -> TicketNoteResponse:
    """Convert a TicketNote ORM instance into a TicketNoteResponse schema."""
    return TicketNoteResponse(
        id=note.id,
        ticket_id=note.ticket_id,
        author_id=note.author_id,
        author_name=note.author.full_name if note.author else None,
        note=note.note,
        is_internal=note.is_internal,
        created_at=note.created_at,
    )


def serialize_ticket_detail(
    ticket: Ticket, include_internal_notes: bool
) -> TicketDetailResponse:
    """Convert a Ticket ORM instance into TicketDetailResponse with visibility filtering."""
    base = serialize_ticket(ticket)
    visible_notes = [
        serialize_note(n)
        for n in ticket.notes
        if include_internal_notes or not n.is_internal
    ]
    return TicketDetailResponse(**base.model_dump(), notes=visible_notes)


def create_ticket(
    db: Session, current_user: User, payload: TicketCreateRequest
) -> TicketResponse:
    """Create and persist a new support ticket in SQLite."""
    if payload.conversation_id is not None:
        conv = (
            db.query(Conversation)
            .filter(Conversation.id == payload.conversation_id)
            .first()
        )
        if conv is None:
            raise HTTPException(
                status_code=status.HTTP_404_NOT_FOUND,
                detail="Referenced conversation not found.",
            )
        if (
            current_user.role != UserRole.ADMIN.value
            and conv.employee_id != current_user.id
        ):
            raise HTTPException(
                status_code=status.HTTP_403_FORBIDDEN,
                detail="Cannot link a ticket to another employee's conversation.",
            )

    ticket = Ticket(
        ticket_code=generate_next_ticket_code(db),
        employee_id=current_user.id,
        conversation_id=payload.conversation_id,
        title=payload.title.strip(),
        description=payload.description.strip(),
        category=payload.category.value,
        priority=payload.priority.value,
        status=TicketStatus.OPEN.value,
    )
    db.add(ticket)
    db.commit()
    db.refresh(ticket)

    loaded = (
        db.query(Ticket)
        .options(joinedload(Ticket.employee), joinedload(Ticket.assigned_admin))
        .filter(Ticket.id == ticket.id)
        .one()
    )
    return serialize_ticket(loaded)


def list_tickets(
    db: Session,
    current_user: User,
    search: Optional[str] = None,
    category: Optional[TicketCategory] = None,
    status_filter: Optional[TicketStatus] = None,
    priority: Optional[TicketPriority] = None,
) -> list[TicketResponse]:
    """List tickets filtered by role (own tickets for employee, all for admin)."""
    query = db.query(Ticket).options(
        joinedload(Ticket.employee), joinedload(Ticket.assigned_admin)
    )

    if current_user.role != UserRole.ADMIN.value:
        query = query.filter(Ticket.employee_id == current_user.id)

    if category is not None:
        query = query.filter(Ticket.category == category.value)
    if status_filter is not None:
        query = query.filter(Ticket.status == status_filter.value)
    if priority is not None:
        query = query.filter(Ticket.priority == priority.value)
    if search and search.strip():
        term = f"%{search.strip()}%"
        query = query.filter(
            or_(
                Ticket.title.ilike(term),
                Ticket.description.ilike(term),
                Ticket.ticket_code.ilike(term),
            )
        )

    tickets = query.order_by(Ticket.created_at.desc(), Ticket.id.desc()).all()
    return [serialize_ticket(t) for t in tickets]


def _load_ticket_or_404(db: Session, ticket_id: int) -> Ticket:
    ticket = (
        db.query(Ticket)
        .options(
            joinedload(Ticket.employee),
            joinedload(Ticket.assigned_admin),
            joinedload(Ticket.notes).joinedload(TicketNote.author),
        )
        .filter(Ticket.id == ticket_id)
        .first()
    )
    if ticket is None:
        raise HTTPException(
            status_code=status.HTTP_404_NOT_FOUND,
            detail="Support ticket not found.",
        )
    return ticket


def get_ticket_detail(
    db: Session, ticket_id: int, current_user: User
) -> TicketDetailResponse:
    """Retrieve a single ticket if owned by the employee or accessed by an admin."""
    ticket = _load_ticket_or_404(db, ticket_id)
    is_admin = current_user.role == UserRole.ADMIN.value
    if not is_admin and ticket.employee_id != current_user.id:
        raise HTTPException(
            status_code=status.HTTP_403_FORBIDDEN,
            detail="You do not have permission to view this ticket.",
        )
    return serialize_ticket_detail(ticket, include_internal_notes=is_admin)


def update_ticket_by_admin(
    db: Session, ticket_id: int, payload: TicketUpdateRequest
) -> TicketDetailResponse:
    """Allow an administrator to update ticket status, priority, or assignment."""
    ticket = _load_ticket_or_404(db, ticket_id)

    if payload.status is not None:
        ticket.status = payload.status.value
    if payload.priority is not None:
        ticket.priority = payload.priority.value
    if "assigned_admin_id" in payload.model_fields_set:
        if payload.assigned_admin_id is not None:
            assignee = (
                db.query(User)
                .filter(
                    User.id == payload.assigned_admin_id,
                    User.role == UserRole.ADMIN.value,
                    User.is_active.is_(True),
                )
                .first()
            )
            if assignee is None:
                raise HTTPException(
                    status_code=status.HTTP_400_BAD_REQUEST,
                    detail="Assigned agent must be an active administrator.",
                )
        ticket.assigned_admin_id = payload.assigned_admin_id

    ticket.updated_at = datetime.now(timezone.utc)
    db.commit()
    db.refresh(ticket)
    refreshed = _load_ticket_or_404(db, ticket.id)
    return serialize_ticket_detail(refreshed, include_internal_notes=True)


def add_ticket_note(
    db: Session, ticket_id: int, author: User, payload: TicketNoteCreateRequest
) -> TicketNoteResponse:
    """Attach a support note to an existing ticket."""
    ticket = _load_ticket_or_404(db, ticket_id)
    note = TicketNote(
        ticket_id=ticket.id,
        author_id=author.id,
        note=payload.note.strip(),
        is_internal=payload.is_internal,
    )
    ticket.updated_at = datetime.now(timezone.utc)
    db.add(note)
    db.commit()
    db.refresh(note)

    loaded_note = (
        db.query(TicketNote)
        .options(joinedload(TicketNote.author))
        .filter(TicketNote.id == note.id)
        .one()
    )
    return serialize_note(loaded_note)


def list_ticket_notes(
    db: Session, ticket_id: int, current_user: User
) -> list[TicketNoteResponse]:
    """List notes for a ticket while enforcing role and internal-note visibility."""
    detail = get_ticket_detail(db, ticket_id, current_user)
    return detail.notes
