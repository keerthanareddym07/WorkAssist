"""Hindsight Persistent Memory integration using the official hindsight-client SDK."""

from dataclasses import dataclass, field
import logging
from typing import Optional

from hindsight_client import Hindsight
from hindsight_client_api.exceptions import ApiException

from app.core.config import settings
from app.models.ticket import Ticket
from app.models.user import User
from app.schemas.ticket import TicketResponse
from app.services.groq_service import AITroubleshootingResult

logger = logging.getLogger(__name__)

NEW_CHAT_DEFAULT_RECALL_QUERY = (
    "Recent employee IT support issues, device environment, recurring problems, and resolutions"
)


@dataclass(frozen=True)
class MemoryRecallContext:
    """Normalized Hindsight recall result for a single employee."""

    bank_id: str
    used_memory: bool = False
    memories: list[str] = field(default_factory=list)
    memory_summary: Optional[str] = None
    hindsight_reachable: bool = True


def get_employee_bank_id(employee_id: int) -> str:
    """Return the strictly isolated Hindsight memory bank ID for an employee."""
    if employee_id <= 0:
        raise ValueError("employee_id must be a positive integer.")
    return f"workassist-employee-{employee_id}"


def _is_hindsight_configured() -> bool:
    base_url = (settings.HINDSIGHT_BASE_URL or "").strip()
    return bool(settings.HINDSIGHT_ENABLED and base_url)


def _create_hindsight_client(timeout_seconds: Optional[float] = None) -> Hindsight:
    """Instantiate an official Hindsight SDK client."""
    timeout = (
        timeout_seconds
        if timeout_seconds is not None
        else settings.HINDSIGHT_TIMEOUT_SECONDS
    )
    api_key = (settings.HINDSIGHT_API_KEY or "").strip() or None
    return Hindsight(
        base_url=settings.HINDSIGHT_BASE_URL.strip(),
        api_key=api_key,
        timeout=timeout,
    )


def _build_memory_summary(memories: list[str]) -> Optional[str]:
    """Build a concise human-readable summary from recalled Hindsight facts."""
    if not memories:
        return None
    count = len(memories)
    preview_items = [
        (item[:140] + "..." if len(item) > 140 else item) for item in memories[:2]
    ]
    joined = " | ".join(preview_items)
    return f"Recalled {count} prior memor{'y' if count == 1 else 'ies'} from Hindsight: {joined}"


def check_hindsight_connection(user: User) -> dict[str, object]:
    """Probe the configured Hindsight server and return status for the current employee."""
    bank_id = get_employee_bank_id(user.id)
    if not _is_hindsight_configured():
        return {
            "enabled": False,
            "reachable": False,
            "base_url": settings.HINDSIGHT_BASE_URL,
            "bank_id": bank_id,
            "api_version": None,
        }

    try:
        with _create_hindsight_client(timeout_seconds=min(settings.HINDSIGHT_TIMEOUT_SECONDS, 3.0)) as client:
            version_resp = client.get_version()
            api_version = getattr(version_resp, "api_version", None)
            return {
                "enabled": True,
                "reachable": True,
                "base_url": settings.HINDSIGHT_BASE_URL,
                "bank_id": bank_id,
                "api_version": api_version,
            }
    except Exception as exc:
        logger.warning("Hindsight health probe failed for %s: %s", bank_id, exc)
        return {
            "enabled": True,
            "reachable": False,
            "base_url": settings.HINDSIGHT_BASE_URL,
            "bank_id": bank_id,
            "api_version": None,
        }


def recall_employee_memories(
    user: User,
    query: str,
    max_results: int = 8,
) -> MemoryRecallContext:
    """Recall relevant memories from the employee's isolated Hindsight bank.

    Never raises on Hindsight network/service failures so ordinary Groq chat continues.
    Never falls back to SQLite conversation history.
    """
    bank_id = get_employee_bank_id(user.id)
    cleaned_query = (query or "").strip() or NEW_CHAT_DEFAULT_RECALL_QUERY
    if not _is_hindsight_configured():
        return MemoryRecallContext(bank_id=bank_id, hindsight_reachable=False)

    try:
        with _create_hindsight_client() as client:
            response = client.recall(
                bank_id=bank_id,
                query=cleaned_query,
                max_tokens=1536,
                budget="mid",
            )
    except ApiException as exc:
        # 404 is expected if the employee's bank does not exist yet before first retain.
        if exc.status == 404:
            logger.info("Hindsight bank %s not initialized yet; returning empty recall.", bank_id)
            return MemoryRecallContext(bank_id=bank_id, hindsight_reachable=True)
        logger.warning("Hindsight API error during recall for %s: %s", bank_id, exc)
        return MemoryRecallContext(bank_id=bank_id, hindsight_reachable=False)
    except Exception as exc:
        logger.warning("Hindsight unavailable during recall for %s: %s", bank_id, exc)
        return MemoryRecallContext(bank_id=bank_id, hindsight_reachable=False)

    raw_results = getattr(response, "results", None) or []
    memories: list[str] = []
    seen: set[str] = set()
    for item in raw_results:
        text = str(getattr(item, "text", "") or "").strip()
        if not text or text in seen:
            continue
        seen.add(text)
        memories.append(text)
        if len(memories) >= max_results:
            break

    if not memories:
        return MemoryRecallContext(bank_id=bank_id, hindsight_reachable=True)

    return MemoryRecallContext(
        bank_id=bank_id,
        used_memory=True,
        memories=memories,
        memory_summary=_build_memory_summary(memories),
        hindsight_reachable=True,
    )


def retain_troubleshooting_memory(
    user: User,
    conversation_id: int,
    user_message: str,
    ai_result: AITroubleshootingResult,
    conversation_title: Optional[str] = None,
    recalled_memories: Optional[list[str]] = None,
) -> bool:
    """Retain relevant employee troubleshooting context in their isolated Hindsight bank."""
    if not _is_hindsight_configured():
        return False

    cleaned_user_msg = user_message.strip()
    if len(cleaned_user_msg) < 4:
        return False

    bank_id = get_employee_bank_id(user.id)
    department = user.department or "General"
    stage = ai_result.troubleshooting_stage.value
    topic = (conversation_title or ai_result.conversation_title or "").strip()

    header = f"Employee {user.full_name} (Department: {department})"
    if topic and topic.lower() != "new support chat":
        header += f" — Topic: {topic}"

    parts = [
        f"{header} reported: {cleaned_user_msg}",
        f"Troubleshooting stage: {stage}.",
    ]
    if recalled_memories:
        historical_context = []
        seen_context = set()
        total_chars = 0
        for memory in recalled_memories:
            cleaned_memory = str(memory).strip()
            if not cleaned_memory or cleaned_memory in seen_context:
                continue
            seen_context.add(cleaned_memory)
            remaining = 1800 - total_chars
            if remaining <= 0:
                break
            cleaned_memory = cleaned_memory[:min(600, remaining)]
            historical_context.append(cleaned_memory)
            total_chars += len(cleaned_memory)
        if historical_context:
            parts.append(
                "Previously recalled Hindsight context (historical; "
                "AI suggestions are not proof of completed actions): "
                + " | ".join(historical_context)
            )
    if ai_result.known_environment:
        parts.append(f"Known device/environment: {ai_result.known_environment}")
    if ai_result.confirmed_failed_steps:
        parts.append(
            "Confirmed failed troubleshooting steps (do NOT repeat blindly): "
            + "; ".join(ai_result.confirmed_failed_steps[:6])
        )
    if ai_result.confirmed_resolved_steps:
        parts.append(
            "Confirmed resolved steps: "
            + "; ".join(ai_result.confirmed_resolved_steps[:6])
        )
    if ai_result.troubleshooting_steps:
        parts.append(
            "AI suggested steps (NOT yet confirmed attempted by employee): "
            + "; ".join(ai_result.troubleshooting_steps[:4])
        )
    if ai_result.follow_up_questions:
        parts.append(
            "Follow-up questions asked: " + "; ".join(ai_result.follow_up_questions[:3])
        )
    if ai_result.ticket_recommended and ai_result.suggested_ticket is not None:
        st = ai_result.suggested_ticket
        parts.append(
            f"Recommended ticket draft (pending employee confirmation): "
            f"[{st.category.value}/{st.priority.value}] {st.title}"
        )

    content = "\n".join(parts)

    try:
        with _create_hindsight_client() as client:
            result = client.retain(
                bank_id=bank_id,
                content=content,
                context=f"workassist_troubleshooting_conv_{conversation_id}",
                metadata={
                    "employee_id": str(user.id),
                    "conversation_id": str(conversation_id),
                    "stage": stage,
                },
                tags=[
                    f"employee:{user.id}",
                    f"conversation:{conversation_id}",
                    f"stage:{stage}",
                ],
            )
            return bool(getattr(result, "success", True))
    except Exception as exc:
        logger.warning("Hindsight retain failed for %s: %s", bank_id, exc)
        return False


def retain_ticket_confirmation_memory(
    user: User,
    conversation_id: int,
    ticket: Ticket | TicketResponse,
) -> bool:
    """Retain a confirmed, saved support ticket record in the employee's Hindsight bank."""
    if not _is_hindsight_configured():
        return False

    bank_id = get_employee_bank_id(user.id)
    category = getattr(ticket.category, "value", ticket.category)
    priority = getattr(ticket.priority, "value", ticket.priority)
    ticket_status = getattr(ticket.status, "value", ticket.status)
    content = (
        f"Employee {user.full_name} confirmed and created support ticket "
        f"{ticket.ticket_code}: '{ticket.title}' "
        f"(Category: {category}, Priority: {priority}, Status: {ticket_status}). "
        f"Details: {ticket.description}"
    )

    try:
        with _create_hindsight_client() as client:
            result = client.retain(
                bank_id=bank_id,
                content=content,
                context=f"workassist_ticket_confirmed_{ticket.ticket_code}",
                metadata={
                    "employee_id": str(user.id),
                    "conversation_id": str(conversation_id),
                    "ticket_code": ticket.ticket_code,
                },
                tags=[
                    f"employee:{user.id}",
                    f"conversation:{conversation_id}",
                    f"ticket:{ticket.ticket_code}",
                ],
            )
            return bool(getattr(result, "success", True))
    except Exception as exc:
        logger.warning(
            "Hindsight retain for confirmed ticket %s failed for %s: %s",
            ticket.ticket_code,
            bank_id,
            exc,
        )
        return False
