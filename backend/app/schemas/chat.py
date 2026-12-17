"""Pydantic schemas for AI chat conversations, messages, and memory signals."""

from datetime import datetime
from typing import Optional

from pydantic import BaseModel, ConfigDict, Field

from app.models.enums import MessageSender, TicketCategory, TicketPriority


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


class ConversationDetailResponse(ConversationResponse):
    """Conversation with its ordered message history."""

    messages: list[MessageResponse] = []


class ChatSendMessageRequest(BaseModel):
    """User message sent to the AI assistant."""

    content: str = Field(..., min_length=1, max_length=4000)


class ConfirmTicketFromChatRequest(BaseModel):
    """Explicit employee confirmation to create a real ticket from chat."""

    title: str = Field(..., min_length=3, max_length=200)
    description: str = Field(..., min_length=5, max_length=5000)
    category: TicketCategory = TicketCategory.OTHER
    priority: TicketPriority = TicketPriority.MEDIUM
