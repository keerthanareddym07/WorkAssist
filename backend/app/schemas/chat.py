"""Pydantic schemas for AI chat conversations, messages, and memory signals."""

from datetime import datetime
from enum import Enum
from typing import Optional

from pydantic import BaseModel, ConfigDict, Field

from app.models.enums import MessageSender, TicketCategory, TicketPriority
from app.schemas.ticket import TicketResponse


class TroubleshootingStage(str, Enum):
    """Structured stage of the AI helpdesk troubleshooting workflow."""

    GATHERING_INFO = "gathering_info"
    TROUBLESHOOTING = "troubleshooting"
    RESOLVED = "resolved"
    READY_FOR_TICKET = "ready_for_ticket"


class ConversationCreateRequest(BaseModel):
    """Payload to start a new AI support conversation."""

    title: Optional[str] = Field(default="New Support Chat", max_length=200)


class SuggestedTicketPayload(BaseModel):
    """Structured ticket draft proposed by Groq before user confirmation."""

    title: str
    description: str
    category: TicketCategory = TicketCategory.OTHER
    priority: TicketPriority = TicketPriority.MEDIUM


class MessageResponse(BaseModel):
    """Serialized chat message including Hindsight memory metadata."""

    model_config = ConfigDict(from_attributes=True)

    id: int
    conversation_id: int
    sender: MessageSender
    content: str
    used_memory: bool = False
    memory_summary: Optional[str] = None
    suggested_ticket_json: Optional[str] = None
    created_at: datetime


class ConversationResponse(BaseModel):
    """Serialized conversation summary."""

    model_config = ConfigDict(from_attributes=True)

    id: int
    employee_id: int
    title: str
    created_at: datetime
    updated_at: datetime
    used_memory: bool = False
    memory_summary: Optional[str] = None
    recalled_memories: list[str] = []


class ConversationDetailResponse(ConversationResponse):
    """Conversation with its ordered message history."""

    messages: list[MessageResponse] = []
    linked_tickets: list[TicketResponse] = []


class ChatSendMessageRequest(BaseModel):
    """User message sent to the AI assistant."""

    content: str = Field(..., min_length=1, max_length=4000)


class ChatTurnResponse(BaseModel):
    """Structured response for a single employee-AI troubleshooting turn."""

    conversation_id: int
    conversation_title: str
    user_message: MessageResponse
    assistant_message: MessageResponse
    troubleshooting_stage: TroubleshootingStage
    follow_up_questions: list[str] = []
    troubleshooting_steps: list[str] = []
    ticket_recommended: bool = False
    suggested_ticket: Optional[SuggestedTicketPayload] = None
    requires_confirmation: bool = False
    used_memory: bool = False
    memory_summary: Optional[str] = None
    recalled_memories: list[str] = []
    model_used: str


class HindsightStatusResponse(BaseModel):
    """Live Hindsight memory connectivity status for the current employee."""

    enabled: bool
    reachable: bool
    base_url: str
    bank_id: str
    api_version: Optional[str] = None


class ConfirmTicketFromChatRequest(BaseModel):
    """Explicit employee confirmation to create a real ticket from chat."""

    title: str = Field(..., min_length=3, max_length=200)
    description: str = Field(..., min_length=5, max_length=5000)
    category: TicketCategory = TicketCategory.OTHER
    priority: TicketPriority = TicketPriority.MEDIUM


class ConfirmTicketFromChatResponse(BaseModel):
    """Result returned after explicit employee confirmation creates a real ticket."""

    conversation_id: int
    ticket: TicketResponse
    confirmation_message: MessageResponse
