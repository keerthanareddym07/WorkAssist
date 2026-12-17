"""Dashboard metrics and analytics queries backed by SQLite."""

from collections import defaultdict
from datetime import datetime, timedelta, timezone

from sqlalchemy import func
from sqlalchemy.orm import Session, joinedload

from app.models.enums import TicketCategory, TicketPriority, TicketStatus, UserRole
from app.models.ticket import Ticket
from app.models.user import User
from app.schemas.analytics import (
    AdminSummaryStats,
    CategoryCount,
    EmployeeDashboardResponse,
    StatusCount,
    TrendPoint,
)
from app.services.ticket_service import serialize_ticket


def get_employee_dashboard(db: Session, employee: User) -> EmployeeDashboardResponse:
    """Compute real ticket counts and recent requests for an employee."""
    tickets = (
        db.query(Ticket)
        .options(joinedload(Ticket.employee), joinedload(Ticket.assigned_admin))
        .filter(Ticket.employee_id == employee.id)
        .order_by(Ticket.created_at.desc(), Ticket.id.desc())
        .all()
    )

    total_tickets = len(tickets)
    open_tickets = sum(
        1
        for t in tickets
        if t.status in {TicketStatus.OPEN.value, TicketStatus.IN_PROGRESS.value}
    )
    resolved_tickets = sum(
        1
        for t in tickets
        if t.status in {TicketStatus.RESOLVED.value, TicketStatus.CLOSED.value}
    )
    pending_tickets = sum(1 for t in tickets if t.status == TicketStatus.PENDING.value)

    return EmployeeDashboardResponse(
        employee_name=employee.full_name,
        total_tickets=total_tickets,
        open_tickets=open_tickets,
        resolved_tickets=resolved_tickets,
        pending_tickets=pending_tickets,
        recent_tickets=[serialize_ticket(t) for t in tickets[:5]],
    )


def get_admin_summary(db: Session) -> AdminSummaryStats:
    """Compute top-level KPI statistics across all tickets and employees."""
    total_tickets = db.query(func.count(Ticket.id)).scalar() or 0
    open_tickets = (
        db.query(func.count(Ticket.id))
        .filter(Ticket.status == TicketStatus.OPEN.value)
        .scalar()
        or 0
    )
    in_progress_tickets = (
        db.query(func.count(Ticket.id))
        .filter(Ticket.status == TicketStatus.IN_PROGRESS.value)
        .scalar()
        or 0
    )
    resolved_tickets = (
        db.query(func.count(Ticket.id))
        .filter(
            Ticket.status.in_([TicketStatus.RESOLVED.value, TicketStatus.CLOSED.value])
        )
        .scalar()
        or 0
    )
    critical_tickets = (
        db.query(func.count(Ticket.id))
        .filter(Ticket.priority == TicketPriority.CRITICAL.value)
        .scalar()
        or 0
    )
    total_employees = (
        db.query(func.count(User.id))
        .filter(User.role == UserRole.EMPLOYEE.value)
        .scalar()
        or 0
    )

    return AdminSummaryStats(
        total_tickets=total_tickets,
        open_tickets=open_tickets,
        in_progress_tickets=in_progress_tickets,
        resolved_tickets=resolved_tickets,
        critical_tickets=critical_tickets,
        total_employees=total_employees,
    )


def get_category_breakdown(db: Session) -> list[CategoryCount]:
    """Return ticket counts for every supported category."""
    rows = (
        db.query(Ticket.category, func.count(Ticket.id))
        .group_by(Ticket.category)
        .all()
    )
    counts = {category: count for category, count in rows}
    return [
        CategoryCount(category=cat.value, count=counts.get(cat.value, 0))
        for cat in TicketCategory
    ]


def get_status_breakdown(db: Session) -> list[StatusCount]:
    """Return ticket counts for every supported status."""
    rows = (
        db.query(Ticket.status, func.count(Ticket.id))
        .group_by(Ticket.status)
        .all()
    )
    counts = {status_val: count for status_val, count in rows}
    return [
        StatusCount(status=st.value, count=counts.get(st.value, 0))
        for st in TicketStatus
    ]


def get_ticket_trends(db: Session, days: int = 7) -> list[TrendPoint]:
    """Return daily ticket creation counts for the last N days (UTC)."""
    today = datetime.now(timezone.utc).date()
    start_date = today - timedelta(days=days - 1)
    start_dt = datetime.combine(start_date, datetime.min.time(), tzinfo=timezone.utc)

    recent_tickets = (
        db.query(Ticket.created_at)
        .filter(Ticket.created_at >= start_dt)
        .all()
    )

    daily_counts: dict[str, int] = defaultdict(int)
    for (created_at,) in recent_tickets:
        if created_at is not None:
            daily_counts[created_at.date().isoformat()] += 1

    points: list[TrendPoint] = []
    for offset in range(days):
        day = start_date + timedelta(days=offset)
        day_str = day.isoformat()
        points.append(TrendPoint(date=day_str, count=daily_counts.get(day_str, 0)))
    return points
