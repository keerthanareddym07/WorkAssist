"""Business logic for AI support conversations, messages, and ticket confirmation."""

from datetime import datetime, timedelta, timezone

from fastapi import HTTPException, status
from sqlalchemy.orm import Session, joinedload

from app.models.conversation import Conversation
from app.models.enums import MessageSender
from app.models.message import Message
from app.models.ticket import Ticket
from app.models.user import User
from app.schemas.chat import (
    ChatSendMessageRequest,
    ChatTurnResponse,
    ConfirmTicketFromChatRequest,
    ConfirmTicketFromChatResponse,
    ConversationCreateRequest,
    ConversationDetailResponse,
    ConversationResponse,
    MessageResponse,
)
from app.schemas.ticket import TicketCreateRequest
from app.services.groq_service import generate_troubleshooting_reply
from app.services.hindsight_service import (
    NEW_CHAT_DEFAULT_RECALL_QUERY,
    recall_employee_memories,
    retain_ticket_confirmation_memory,
    retain_troubleshooting_memory,
)
from app.services.ticket_service import create_ticket, serialize_ticket


def _get_owned_conversation_or_404(
    db: Session, conversation_id: int, current_user: User
) -> Conversation:
    """Load a conversation with messages and enforce strict employee ownership."""
    conv = (
        db.query(Conversation)
        .options(joinedload(Conversation.messages))
        .filter(Conversation.id == conversation_id)
        .first()
    )
    if conv is None:
        raise HTTPException(
            status_code=status.HTTP_404_NOT_FOUND,
            detail="Conversation not found.",
        )
    if conv.employee_id != current_user.id:
        raise HTTPException(
            status_code=status.HTTP_403_FORBIDDEN,
            detail="You do not have permission to access this conversation.",
        )
    return conv


def _load_linked_tickets(db: Session, conversation_id: int) -> list[Ticket]:
    """Load real saved tickets associated with a conversation."""
    return (
        db.query(Ticket)
        .options(joinedload(Ticket.employee), joinedload(Ticket.assigned_admin))
        .filter(Ticket.conversation_id == conversation_id)
        .order_by(Ticket.created_at.asc(), Ticket.id.asc())
        .all()
    )


def create_conversation(
    db: Session, current_user: User, payload: ConversationCreateRequest
) -> ConversationResponse:
    """Create a new support chat conversation and recall relevant Hindsight memories."""
    title = (payload.title or "").strip() or "New Support Chat"
    conv = Conversation(
        employee_id=current_user.id,
        title=title[:200],
    )
    db.add(conv)
    db.commit()
    db.refresh(conv)

    recall_query = (
        title
        if title.lower() != "new support chat"
        else NEW_CHAT_DEFAULT_RECALL_QUERY
    )
    memory_ctx = recall_employee_memories(user=current_user, query=recall_query)

    return ConversationResponse(
        id=conv.id,
        employee_id=conv.employee_id,
        title=conv.title,
        created_at=conv.created_at,
        updated_at=conv.updated_at,
        used_memory=memory_ctx.used_memory,
        memory_summary=memory_ctx.memory_summary,
        recalled_memories=memory_ctx.memories,
    )


def list_conversations(db: Session, current_user: User) -> list[ConversationResponse]:
    """List all conversations belonging to the authenticated employee."""
    rows = (
        db.query(Conversation)
        .filter(Conversation.employee_id == current_user.id)
        .order_by(Conversation.updated_at.desc(), Conversation.id.desc())
        .all()
    )
    return [ConversationResponse.model_validate(row) for row in rows]


def get_conversation_detail(
    db: Session, conversation_id: int, current_user: User
) -> ConversationDetailResponse:
    """Return a conversation with ordered messages and linked tickets."""
    conv = _get_owned_conversation_or_404(db, conversation_id, current_user)
    linked = _load_linked_tickets(db, conv.id)
    return ConversationDetailResponse(
        id=conv.id,
        employee_id=conv.employee_id,
        title=conv.title,
        created_at=conv.created_at,
        updated_at=conv.updated_at,
        messages=[MessageResponse.model_validate(m) for m in conv.messages],
        linked_tickets=[serialize_ticket(t) for t in linked],
    )


def delete_conversation(
    db: Session, conversation_id: int, current_user: User
) -> None:
    """Delete an employee-owned conversation while preserving linked tickets."""
    conv = _get_owned_conversation_or_404(db, conversation_id, current_user)
    linked = db.query(Ticket).filter(Ticket.conversation_id == conv.id).all()
    for ticket in linked:
        ticket.conversation_id = None
    db.delete(conv)
    db.commit()


def _build_recall_query(conv: Conversation, latest_content: str) -> str:
    """Build a focused Hindsight recall query capturing topic, device, and prior outcomes."""
    parts = [latest_content.strip()]
    title = (conv.title or "").strip()
    if (
        title
        and title.lower() != "new support chat"
        and title.lower() not in latest_content.lower()
    ):
        parts.insert(0, title)
    # Surface employee device/OS facts and prior troubleshooting attempts in the same recall
    parts.append("device OS prior troubleshooting attempts and outcomes")
    return " | ".join(parts)


def send_chat_message(
    db: Session,
    conversation_id: int,
    current_user: User,
    payload: ChatSendMessageRequest,
) -> ChatTurnResponse:
    """Send an employee message, run Groq AI troubleshooting, and save both messages."""
    content = payload.content.strip()
    if not content:
        raise HTTPException(
            status_code=status.HTTP_422_UNPROCESSABLE_ENTITY,
            detail="Message content cannot be empty.",
        )

    conv = _get_owned_conversation_or_404(db, conversation_id, current_user)
    linked_tickets = _load_linked_tickets(db, conv.id)
    recall_query = _build_recall_query(conv, content)
    memory_ctx = recall_employee_memories(user=current_user, query=recall_query)

    ai_result = generate_troubleshooting_reply(
        user=current_user,
        history=list(conv.messages),
        latest_user_content=content,
        linked_tickets=linked_tickets,
        recalled_memories=memory_ctx.memories if memory_ctx.used_memory else None,
    )

    now = datetime.now(timezone.utc)
    user_msg = Message(
        conversation_id=conv.id,
        sender=MessageSender.USER.value,
        content=content,
        created_at=now,
    )
    suggested_json = (
        ai_result.suggested_ticket.model_dump_json()
        if ai_result.suggested_ticket is not None
        else None
    )
    assistant_msg = Message(
        conversation_id=conv.id,
        sender=MessageSender.ASSISTANT.value,
        content=ai_result.reply,
        used_memory=memory_ctx.used_memory,
        memory_summary=memory_ctx.memory_summary if memory_ctx.used_memory else None,
        suggested_ticket_json=suggested_json,
        created_at=now + timedelta(milliseconds=1),
    )

    if conv.title == "New Support Chat":
        if ai_result.conversation_title:
            conv.title = ai_result.conversation_title[:200]
        else:
            conv.title = content[:60].strip() or "Support Chat"
    conv.updated_at = now + timedelta(milliseconds=1)

    db.add(user_msg)
    db.add(assistant_msg)
    db.commit()
    db.refresh(user_msg)
    db.refresh(assistant_msg)
    db.refresh(conv)

    retain_troubleshooting_memory(
        user=current_user,
        conversation_id=conv.id,
        user_message=content,
        ai_result=ai_result,
        conversation_title=conv.title,
        recalled_memories=memory_ctx.memories if memory_ctx.used_memory else None,
    )

    return ChatTurnResponse(
        conversation_id=conv.id,
        conversation_title=conv.title,
        user_message=MessageResponse.model_validate(user_msg),
        assistant_message=MessageResponse.model_validate(assistant_msg),
        troubleshooting_stage=ai_result.troubleshooting_stage,
        follow_up_questions=ai_result.follow_up_questions,
        troubleshooting_steps=ai_result.troubleshooting_steps,
        ticket_recommended=ai_result.ticket_recommended,
        suggested_ticket=ai_result.suggested_ticket,
        requires_confirmation=ai_result.ticket_recommended,
        used_memory=memory_ctx.used_memory,
        memory_summary=memory_ctx.memory_summary if memory_ctx.used_memory else None,
        recalled_memories=memory_ctx.memories,
        model_used=ai_result.model_used,
    )


def confirm_ticket_from_chat(
    db: Session,
    conversation_id: int,
    current_user: User,
    payload: ConfirmTicketFromChatRequest,
) -> ConfirmTicketFromChatResponse:
    """Create a real support ticket only after explicit employee confirmation."""
    conv = _get_owned_conversation_or_404(db, conversation_id, current_user)

    ticket = create_ticket(
        db=db,
        current_user=current_user,
        payload=TicketCreateRequest(
            title=payload.title,
            description=payload.description,
            category=payload.category,
            priority=payload.priority,
            conversation_id=conv.id,
        ),
    )

    now = datetime.now(timezone.utc)
    confirm_msg = Message(
        conversation_id=conv.id,
        sender=MessageSender.SYSTEM.value,
        content=(
            f"Support ticket {ticket.ticket_code} has been created and saved "
            f"(Status: {ticket.status.value}, Priority: {ticket.priority.value}, "
            f"Category: {ticket.category.value})."
        ),
        created_at=now,
    )
    conv.updated_at = now
    db.add(confirm_msg)
    db.commit()
    db.refresh(confirm_msg)

    retain_ticket_confirmation_memory(
        user=current_user,
        conversation_id=conv.id,
        ticket=ticket,
    )

    return ConfirmTicketFromChatResponse(
        conversation_id=conv.id,
        ticket=ticket,
        confirmation_message=MessageResponse.model_validate(confirm_msg),
    )
