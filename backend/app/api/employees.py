"""Employee profile, dashboard, ticket history, and admin directory endpoints."""

from typing import Optional

from fastapi import APIRouter, Depends, Query
from sqlalchemy.orm import Session

from app.api.deps import get_current_user, require_admin
from app.database import get_db
from app.models.enums import TicketCategory, TicketPriority, TicketStatus, UserRole
from app.models.user import User
from app.schemas.analytics import EmployeeDashboardResponse
from app.schemas.auth import UserResponse
from app.schemas.ticket import TicketResponse
from app.services.analytics_service import get_employee_dashboard
from app.services.ticket_service import list_tickets

router = APIRouter(prefix="/api/employees", tags=["Employees"])


@router.get("/profile", response_model=UserResponse)
def get_employee_profile(current_user: User = Depends(get_current_user)):
    """Return the authenticated user's profile details."""
    return current_user


@router.get("/dashboard", response_model=EmployeeDashboardResponse)
def employee_dashboard(
    current_user: User = Depends(get_current_user),
    db: Session = Depends(get_db),
):
    """Return real-time SQLite KPI counts and recent tickets for the logged-in user."""
    return get_employee_dashboard(db, current_user)


@router.get("/tickets", response_model=list[TicketResponse])
def employee_ticket_history(
    search: Optional[str] = Query(default=None),
    category: Optional[TicketCategory] = Query(default=None),
    status_filter: Optional[TicketStatus] = Query(default=None, alias="status"),
    priority: Optional[TicketPriority] = Query(default=None),
    current_user: User = Depends(get_current_user),
    db: Session = Depends(get_db),
):
    """Return ticket history belonging to the authenticated employee."""
    return list_tickets(
        db=db,
        current_user=current_user,
        search=search,
        category=category,
        status_filter=status_filter,
        priority=priority,
    )


@router.get("", response_model=list[UserResponse])
@router.get("/", response_model=list[UserResponse], include_in_schema=False)
def list_employees(
    _admin: User = Depends(require_admin),
    db: Session = Depends(get_db),
):
    """Admin-only endpoint listing all registered employees."""
    return (
        db.query(User)
        .filter(User.role == UserRole.EMPLOYEE.value)
        .order_by(User.full_name.asc())
        .all()
    )


@router.get("/admins", response_model=list[UserResponse])
def list_support_agents(
    _admin: User = Depends(require_admin),
    db: Session = Depends(get_db),
):
    """Admin-only endpoint listing support agents/admins for ticket assignment."""
    return (
        db.query(User)
        .filter(User.role == UserRole.ADMIN.value, User.is_active.is_(True))
        .order_by(User.full_name.asc())
        .all()
    )
