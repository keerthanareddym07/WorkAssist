"""Support ticket CRUD, status/assignment management, and internal notes routes."""

from typing import Optional

from fastapi import APIRouter, Depends, Query, status
from pydantic import BaseModel
from sqlalchemy.orm import Session

from app.api.deps import get_current_user, require_admin
from app.database import get_db
from app.models.enums import TicketCategory, TicketPriority, TicketStatus
from app.models.user import User
from app.schemas.ticket import (
    TicketCreateRequest,
    TicketDetailResponse,
    TicketNoteCreateRequest,
    TicketNoteResponse,
    TicketResponse,
    TicketUpdateRequest,
)
from app.services.ticket_service import (
    add_ticket_note,
    create_ticket,
    get_ticket_detail,
    list_ticket_notes,
    list_tickets,
    update_ticket_by_admin,
)

router = APIRouter(prefix="/api/tickets", tags=["Tickets"])


class TicketStatusUpdateRequest(BaseModel):
    """Request body for updating only ticket status."""

    status: TicketStatus


class TicketAssignRequest(BaseModel):
    """Request body for assigning or unassigning a support agent."""

    assigned_admin_id: Optional[int] = None


@router.post(
    "",
    response_model=TicketResponse,
    status_code=status.HTTP_201_CREATED,
)
@router.post(
    "/",
    response_model=TicketResponse,
    status_code=status.HTTP_201_CREATED,
    include_in_schema=False,
)
def create_support_ticket(
    payload: TicketCreateRequest,
    current_user: User = Depends(get_current_user),
    db: Session = Depends(get_db),
):
    """Create a new support ticket for the authenticated user."""
    return create_ticket(db, current_user, payload)


@router.get("", response_model=list[TicketResponse])
@router.get("/", response_model=list[TicketResponse], include_in_schema=False)
def get_tickets(
    search: Optional[str] = Query(default=None),
    category: Optional[TicketCategory] = Query(default=None),
    status_filter: Optional[TicketStatus] = Query(default=None, alias="status"),
    priority: Optional[TicketPriority] = Query(default=None),
    current_user: User = Depends(get_current_user),
    db: Session = Depends(get_db),
):
    """List tickets (employees see own tickets; admins see all tickets)."""
    return list_tickets(
        db=db,
        current_user=current_user,
        search=search,
        category=category,
        status_filter=status_filter,
        priority=priority,
    )


@router.get("/{ticket_id}", response_model=TicketDetailResponse)
def get_ticket_by_id(
    ticket_id: int,
    current_user: User = Depends(get_current_user),
    db: Session = Depends(get_db),
):
    """Get full details for a single ticket (enforcing ownership for employees)."""
    return get_ticket_detail(db, ticket_id, current_user)


@router.patch("/{ticket_id}", response_model=TicketDetailResponse)
def update_ticket(
    ticket_id: int,
    payload: TicketUpdateRequest,
    _admin: User = Depends(require_admin),
    db: Session = Depends(get_db),
):
    """Admin-only endpoint to update ticket status, priority, or assignment."""
    return update_ticket_by_admin(db, ticket_id, payload)


@router.patch("/{ticket_id}/status", response_model=TicketDetailResponse)
def change_ticket_status(
    ticket_id: int,
    payload: TicketStatusUpdateRequest,
    _admin: User = Depends(require_admin),
    db: Session = Depends(get_db),
):
    """Admin-only convenience endpoint to update ticket status."""
    return update_ticket_by_admin(
        db, ticket_id, TicketUpdateRequest(status=payload.status)
    )


@router.patch("/{ticket_id}/assign", response_model=TicketDetailResponse)
def assign_ticket(
    ticket_id: int,
    payload: TicketAssignRequest,
    _admin: User = Depends(require_admin),
    db: Session = Depends(get_db),
):
    """Admin-only convenience endpoint to assign a support agent."""
    return update_ticket_by_admin(
        db,
        ticket_id,
        TicketUpdateRequest(assigned_admin_id=payload.assigned_admin_id),
    )


@router.post(
    "/{ticket_id}/notes",
    response_model=TicketNoteResponse,
    status_code=status.HTTP_201_CREATED,
)
def create_ticket_note(
    ticket_id: int,
    payload: TicketNoteCreateRequest,
    current_admin: User = Depends(require_admin),
    db: Session = Depends(get_db),
):
    """Admin-only endpoint to add a support note to a ticket."""
    return add_ticket_note(db, ticket_id, current_admin, payload)


@router.get("/{ticket_id}/notes", response_model=list[TicketNoteResponse])
def get_ticket_notes(
    ticket_id: int,
    current_user: User = Depends(get_current_user),
    db: Session = Depends(get_db),
):
    """List notes for a ticket (internal notes hidden from employees)."""
    return list_ticket_notes(db, ticket_id, current_user)
