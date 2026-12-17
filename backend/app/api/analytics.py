"""Administrator analytics and reporting endpoints."""

from fastapi import APIRouter, Depends, Query
from sqlalchemy.orm import Session

from app.api.deps import require_admin
from app.database import get_db
from app.models.user import User
from app.schemas.analytics import (
    AdminSummaryStats,
    CategoryCount,
    StatusCount,
    TrendPoint,
)
from app.services.analytics_service import (
    get_admin_summary,
    get_category_breakdown,
    get_status_breakdown,
    get_ticket_trends,
)

router = APIRouter(prefix="/api/analytics", tags=["Analytics"])


@router.get("/summary", response_model=AdminSummaryStats)
def analytics_summary(
    _admin: User = Depends(require_admin),
    db: Session = Depends(get_db),
):
    """Return top-level KPI metrics for the administrator dashboard."""
    return get_admin_summary(db)


@router.get("/by-category", response_model=list[CategoryCount])
def analytics_by_category(
    _admin: User = Depends(require_admin),
    db: Session = Depends(get_db),
):
    """Return ticket counts grouped by category."""
    return get_category_breakdown(db)


@router.get("/by-status", response_model=list[StatusCount])
def analytics_by_status(
    _admin: User = Depends(require_admin),
    db: Session = Depends(get_db),
):
    """Return ticket counts grouped by status."""
    return get_status_breakdown(db)


@router.get("/trends", response_model=list[TrendPoint])
def analytics_trends(
    days: int = Query(default=7, ge=1, le=90),
    _admin: User = Depends(require_admin),
    db: Session = Depends(get_db),
):
    """Return daily ticket creation trend counts for the past N days."""
    return get_ticket_trends(db, days=days)
