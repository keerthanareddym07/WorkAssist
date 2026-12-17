"""Pydantic schemas for support tickets and internal notes."""

from datetime import datetime
from typing import Optional

from pydantic import BaseModel, ConfigDict, Field

from app.models.enums import TicketCategory, TicketPriority, TicketStatus


class TicketCreateRequest(BaseModel):
    """Payload to create a new support ticket."""

    title: str = Field(..., min_length=3, max_length=200)
    description: str = Field(..., min_length=5, max_length=5000)
    category: TicketCategory = TicketCategory.OTHER
    priority: TicketPriority = TicketPriority.MEDIUM
    conversation_id: Optional[int] = None


class TicketUpdateRequest(BaseModel):
    """Admin payload to update ticket status, priority, or assignment."""

    status: Optional[TicketStatus] = None
    priority: Optional[TicketPriority] = None
    assigned_admin_id: Optional[int] = None


class TicketNoteCreateRequest(BaseModel):
    """Payload to add a support note to a ticket."""

    note: str = Field(..., min_length=2, max_length=3000)
    is_internal: bool = True


class TicketNoteResponse(BaseModel):
    """Serialized ticket note returned by the API."""

    model_config = ConfigDict(from_attributes=True)

    id: int
    ticket_id: int
    author_id: int
    author_name: Optional[str] = None
    note: str
    is_internal: bool
    created_at: datetime


class TicketResponse(BaseModel):
    """Serialized support ticket returned by the API."""

    model_config = ConfigDict(from_attributes=True)

    id: int
    ticket_code: str
    employee_id: int
    employee_name: Optional[str] = None
    employee_email: Optional[str] = None
    employee_department: Optional[str] = None
    assigned_admin_id: Optional[int] = None
    assigned_admin_name: Optional[str] = None
    conversation_id: Optional[int] = None
    title: str
    description: str
    category: TicketCategory
    priority: TicketPriority
    status: TicketStatus
    created_at: datetime
    updated_at: datetime


class TicketDetailResponse(TicketResponse):
    """Detailed ticket view including support notes."""

    notes: list[TicketNoteResponse] = []
