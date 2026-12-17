"""Conversation and Groq AI troubleshooting chat REST API routes."""

from fastapi import APIRouter, Depends, Response, status
from sqlalchemy.orm import Session

from app.api.deps import get_current_user
from app.database import get_db
from app.models.user import User
from app.schemas.chat import (
    ChatSendMessageRequest,
    ChatTurnResponse,
    ConfirmTicketFromChatRequest,
    ConfirmTicketFromChatResponse,
    ConversationCreateRequest,
    ConversationDetailResponse,
    ConversationResponse,
    HindsightStatusResponse,
)
from app.services.chat_service import (
    confirm_ticket_from_chat,
    create_conversation,
    delete_conversation,
    get_conversation_detail,
    list_conversations,
    send_chat_message,
)
from app.services.hindsight_service import check_hindsight_connection

router = APIRouter(prefix="/api/chat", tags=["Chat"])


@router.get("/memory/status", response_model=HindsightStatusResponse)
def get_memory_status(current_user: User = Depends(get_current_user)):
    """Check Hindsight persistent memory connectivity and return the user's bank ID."""
    return check_hindsight_connection(current_user)


@router.post(
    "/conversations",
    response_model=ConversationResponse,
    status_code=status.HTTP_201_CREATED,
)
def start_conversation(
    payload: ConversationCreateRequest | None = None,
    current_user: User = Depends(get_current_user),
    db: Session = Depends(get_db),
):
    """Create a new AI troubleshooting conversation for the authenticated user."""
    req = payload or ConversationCreateRequest()
    return create_conversation(db, current_user, req)


@router.get("/conversations", response_model=list[ConversationResponse])
def get_my_conversations(
    current_user: User = Depends(get_current_user),
    db: Session = Depends(get_db),
):
    """List all conversations owned by the authenticated user."""
    return list_conversations(db, current_user)


@router.get(
    "/conversations/{conversation_id}",
    response_model=ConversationDetailResponse,
)
def get_conversation(
    conversation_id: int,
    current_user: User = Depends(get_current_user),
    db: Session = Depends(get_db),
):
    """Retrieve a single conversation along with its ordered messages and tickets."""
    return get_conversation_detail(db, conversation_id, current_user)


@router.delete(
    "/conversations/{conversation_id}",
    status_code=status.HTTP_204_NO_CONTENT,
)
def remove_conversation(
    conversation_id: int,
    current_user: User = Depends(get_current_user),
    db: Session = Depends(get_db),
):
    """Delete an owned conversation while unlinking any saved tickets."""
    delete_conversation(db, conversation_id, current_user)
    return Response(status_code=status.HTTP_204_NO_CONTENT)


@router.post(
    "/conversations/{conversation_id}/messages",
    response_model=ChatTurnResponse,
)
def post_chat_message(
    conversation_id: int,
    payload: ChatSendMessageRequest,
    current_user: User = Depends(get_current_user),
    db: Session = Depends(get_db),
):
    """Send an employee message, run Groq AI troubleshooting, and persist the turn."""
    return send_chat_message(db, conversation_id, current_user, payload)


@router.post(
    "/conversations/{conversation_id}/confirm-ticket",
    response_model=ConfirmTicketFromChatResponse,
    status_code=status.HTTP_201_CREATED,
)
def confirm_ticket_creation(
    conversation_id: int,
    payload: ConfirmTicketFromChatRequest,
    current_user: User = Depends(get_current_user),
    db: Session = Depends(get_db),
):
    """Create a real support ticket in SQLite after explicit employee confirmation."""
    return confirm_ticket_from_chat(db, conversation_id, current_user, payload)
