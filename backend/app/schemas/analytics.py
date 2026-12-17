"""Pydantic schemas for employee and administrator dashboards & analytics."""

from pydantic import BaseModel

from app.schemas.ticket import TicketResponse


class EmployeeDashboardResponse(BaseModel):
    """KPI summary and recent tickets for an employee dashboard."""

    employee_name: str
    total_tickets: int
    open_tickets: int
    resolved_tickets: int
    pending_tickets: int
    recent_tickets: list[TicketResponse]


class AdminSummaryStats(BaseModel):
    """Top-level KPI summary for the administrator dashboard."""

    total_tickets: int
    open_tickets: int
    in_progress_tickets: int
    resolved_tickets: int
    critical_tickets: int
    total_employees: int


class CategoryCount(BaseModel):
    category: str
    count: int


class StatusCount(BaseModel):
    status: str
    count: int


class TrendPoint(BaseModel):
    date: str
    count: int
