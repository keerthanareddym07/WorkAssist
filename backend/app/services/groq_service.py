"""Groq LLM integration for AI-powered structured IT troubleshooting."""

from dataclasses import dataclass, field
import json
import logging
import re
from typing import Any, Optional

from fastapi import HTTPException, status
import groq
from groq import Groq

from app.core.config import settings
from app.models.enums import MessageSender, TicketCategory, TicketPriority
from app.models.message import Message
from app.models.ticket import Ticket
from app.models.user import User
from app.schemas.chat import SuggestedTicketPayload, TroubleshootingStage

logger = logging.getLogger(__name__)

DEFAULT_SUPPORTED_GROQ_MODEL = "openai/gpt-oss-120b"
FALLBACK_GROQ_MODELS: tuple[str, ...] = (
    "openai/gpt-oss-120b",
    "openai/gpt-oss-20b",
    "qwen/qwen3.8-27b",
)
DEPRECATED_GROQ_MODELS = {
    "llama-3.3-70b-versatile",
    "llama-3.1-70b-versatile",
    "llama-3.1-8b-instant",
    "llama3-70b-8192",
    "llama3-8b-8192",
    "mixtral-8x7b-32768",
    "gemma2-9b-it",
}

_CATEGORY_LOOKUP = {item.value.lower(): item for item in TicketCategory}
_CATEGORY_ALIASES = {
    "account": TicketCategory.ACCOUNT_AND_ACCESS,
    "access": TicketCategory.ACCOUNT_AND_ACCESS,
    "account & access": TicketCategory.ACCOUNT_AND_ACCESS,
    "account_and_access": TicketCategory.ACCOUNT_AND_ACCESS,
    "sso": TicketCategory.ACCOUNT_AND_ACCESS,
    "permissions": TicketCategory.ACCOUNT_AND_ACCESS,
    "mail": TicketCategory.EMAIL,
    "outlook": TicketCategory.EMAIL,
    "wifi": TicketCategory.NETWORK,
    "wi-fi": TicketCategory.NETWORK,
    "vpn": TicketCategory.NETWORK,
}
_PRIORITY_LOOKUP = {item.value.lower(): item for item in TicketPriority}
_STAGE_LOOKUP = {item.value.lower(): item for item in TroubleshootingStage}

_TICKET_CODE_PATTERN = re.compile(r"\bWA-\d+\b", flags=re.IGNORECASE)
_CREATED_CLAIM_PATTERN = re.compile(
    r"\b(?:i have|i've|we have|we've)?\s*(?:created|opened|logged|submitted|filed)\s+"
    r"(?:a\s+|the\s+|your\s+)?(?:support\s+)?ticket\b",
    flags=re.IGNORECASE,
)


@dataclass(frozen=True)
class AITroubleshootingResult:
    """Normalized structured output returned by Groq troubleshooting."""

    reply: str
    troubleshooting_stage: TroubleshootingStage
    follow_up_questions: list[str]
    troubleshooting_steps: list[str]
    ticket_recommended: bool
    suggested_ticket: Optional[SuggestedTicketPayload]
    conversation_title: Optional[str]
    model_used: str
    known_environment: Optional[str] = None
    confirmed_failed_steps: list[str] = field(default_factory=list)
    confirmed_resolved_steps: list[str] = field(default_factory=list)


def is_groq_configured() -> bool:
    """Return True when a non-placeholder GROQ_API_KEY is present."""
    key = (settings.GROQ_API_KEY or "").strip()
    return bool(key and key != "your_groq_api_key_here")


def resolve_groq_model(configured_model: Optional[str] = None) -> str:
    """Return a currently supported Groq chat model name."""
    raw = (configured_model if configured_model is not None else settings.GROQ_MODEL) or ""
    candidate = raw.strip()
    if not candidate or candidate.lower() in DEPRECATED_GROQ_MODELS:
        return DEFAULT_SUPPORTED_GROQ_MODEL
    return candidate


def _candidate_models() -> list[str]:
    primary = resolve_groq_model()
    candidates = [primary]
    for fallback in FALLBACK_GROQ_MODELS:
        if fallback not in candidates:
            candidates.append(fallback)
    return candidates


def _build_system_prompt(
    user: User,
    linked_tickets: Optional[list[Ticket]] = None,
    recalled_memories: Optional[list[str]] = None,
) -> str:
    """Build the structured IT helpdesk system prompt with strict grounding rules."""
    ticket_context = "None. No support ticket has been created for this conversation yet."
    if linked_tickets:
        lines = [
            f"- {t.ticket_code}: {t.title} (Status: {t.status}, Priority: {t.priority})"
            for t in linked_tickets
        ]
        ticket_context = "\n".join(lines)

    memory_section = ""
    if recalled_memories:
        mem_lines = "\n".join(f"- {mem}" for mem in recalled_memories)
        memory_section = (
            "Recalled persistent Hindsight memories for this employee (from prior sessions):\n"
            f"{mem_lines}\n"
            "MEMORY GROUNDING RULES:\n"
            "- Treat device model, OS, department, and symptoms stated in recalled memories as KNOWN facts; "
            "do NOT ask the employee for them again unless they mention switching devices.\n"
            "- Distinguish CONFIRMED attempted/failed steps from steps that were only SUGGESTED earlier.\n"
            "- Do NOT recommend steps that are confirmed to have already failed for this issue unless a "
            "prerequisite changed and you explicitly explain why retrying is worthwhile.\n"
            "- NEVER fabricate prior attempts or assume an unconfirmed suggested step was completed.\n\n"
        )

    department = user.department or "General"
    return (
        "You are WorkAssist AI, an enterprise IT helpdesk troubleshooting assistant.\n"
        f"Authenticated employee: {user.full_name} (Department: {department}, Role: {user.role}).\n"
        f"Existing saved tickets linked to this conversation:\n{ticket_context}\n\n"
        f"{memory_section}"
        "Follow this structured troubleshooting workflow:\n"
        "1. gathering_info: FIRST check recalled Hindsight memories and current conversation history for "
        "device/OS, affected app, and prior attempts. Ask 1-2 concise follow-up questions ONLY for "
        "genuinely missing details (such as current error message, scope, or whether an unconfirmed prior "
        "suggestion was tried). NEVER re-ask for device model, OS, or facts already present in memory or history.\n"
        "2. troubleshooting: When you have enough context, provide 2-4 focused, actionable, non-redundant "
        "troubleshooting steps (maximum 4 steps) tailored to the known device/OS, skipping any steps already "
        "confirmed to have failed. Never output long generic checklists.\n"
        "3. resolved: When the employee confirms the issue is fixed, acknowledge the resolution "
        "and set ticket_recommended to false.\n"
        "4. ready_for_ticket: Recommend a ticket ONLY when troubleshooting did not resolve the "
        "problem (including when prior attempts already failed and no further safe self-service steps remain) "
        "or when admin intervention is clearly required (hardware replacement/docking, "
        "account/SSO/permission provisioning, persistent crashes, or infrastructure outages). "
        "Set ticket_recommended to true, populate suggested_ticket, and ask the employee to "
        "review and confirm ticket creation.\n\n"
        "STRICT RULES:\n"
        "- NEVER invent or mention any fake ticket ID or ticket code (such as WA-1006 or #1234).\n"
        "- NEVER claim that a ticket has already been created, logged, or submitted unless it "
        "appears in 'Existing saved tickets linked to this conversation' above.\n"
        "- NEVER invent prior troubleshooting attempts or assume the employee executed a previously suggested step "
        "unless they explicitly confirmed doing so.\n"
        "- Ticket creation ONLY happens after the employee explicitly confirms.\n"
        "- Make sure 'reply' is a complete, clear, polite conversational message for the employee.\n"
        "- Allowed category values: Hardware, Software, Network, Account and Access, Email, Other.\n"
        "- Allowed priority values: Low, Medium, High, Critical.\n\n"
        "Respond ONLY with a valid JSON object matching this exact structure:\n"
        "{\n"
        '  "reply": "string",\n'
        '  "troubleshooting_stage": "gathering_info | troubleshooting | resolved | ready_for_ticket",\n'
        '  "follow_up_questions": ["string (only genuinely missing info)"],\n'
        '  "troubleshooting_steps": ["string (2-4 focused steps max, excluding confirmed-failed steps)"],\n'
        '  "ticket_recommended": false,\n'
        '  "suggested_ticket": null | {\n'
        '    "title": "string (5-12 words)",\n'
        '    "description": "string (clear summary including symptoms and confirmed steps tried)",\n'
        '    "category": "Hardware | Software | Network | Account and Access | Email | Other",\n'
        '    "priority": "Low | Medium | High | Critical"\n'
        "  },\n"
        '  "memory_observations": {\n'
        '    "known_device_or_environment": "string or null (only explicitly stated/recalled device, OS, app facts)",\n'
        '    "confirmed_failed_steps": ["string (only steps explicitly confirmed tried and failed)"],\n'
        '    "confirmed_resolved_steps": ["string (only steps explicitly confirmed to have worked)"]\n'
        "  },\n"
        '  "conversation_title": "string (short 3-6 word topic title)"\n'
        "}"
    )


def _build_message_history(
    system_prompt: str,
    history: list[Message],
    latest_user_content: str,
    max_history: int = 20,
) -> list[dict[str, str]]:
    """Convert persisted conversation messages into Groq chat messages."""
    messages: list[dict[str, str]] = [{"role": "system", "content": system_prompt}]
    for msg in history[-max_history:]:
        if msg.sender == MessageSender.USER.value:
            role = "user"
        elif msg.sender == MessageSender.ASSISTANT.value:
            role = "assistant"
        else:
            role = "system"
        messages.append({"role": role, "content": msg.content})

    messages.append({"role": "user", "content": latest_user_content})
    return messages


def _extract_json_payload(raw_text: str) -> Optional[dict[str, Any]]:
    """Parse JSON returned by Groq, stripping markdown fences if present."""
    cleaned = raw_text.strip()
    if cleaned.startswith("```"):
        cleaned = re.sub(r"^```(?:json)?\s*", "", cleaned, flags=re.IGNORECASE)
        cleaned = re.sub(r"\s*```$", "", cleaned)

    try:
        parsed = json.loads(cleaned)
        return parsed if isinstance(parsed, dict) else None
    except json.JSONDecodeError:
        match = re.search(r"\{.*\}", cleaned, flags=re.DOTALL)
        if not match:
            return None
        try:
            parsed = json.loads(match.group(0))
            return parsed if isinstance(parsed, dict) else None
        except json.JSONDecodeError:
            return None


def _normalize_str_list(value: Any) -> list[str]:
    if not isinstance(value, list):
        return []
    items: list[str] = []
    for entry in value:
        text = str(entry).strip()
        if text:
            items.append(text)
    return items


def _normalize_stage(
    raw_stage: Any,
    ticket_recommended: bool,
    follow_up_questions: list[str],
    troubleshooting_steps: list[str],
) -> TroubleshootingStage:
    key = str(raw_stage or "").strip().lower()
    if key in _STAGE_LOOKUP:
        stage = _STAGE_LOOKUP[key]
    elif ticket_recommended:
        stage = TroubleshootingStage.READY_FOR_TICKET
    elif troubleshooting_steps:
        stage = TroubleshootingStage.TROUBLESHOOTING
    elif follow_up_questions:
        stage = TroubleshootingStage.GATHERING_INFO
    else:
        stage = TroubleshootingStage.TROUBLESHOOTING

    if ticket_recommended and stage != TroubleshootingStage.READY_FOR_TICKET:
        return TroubleshootingStage.READY_FOR_TICKET
    return stage


def _normalize_category(raw_category: Any) -> TicketCategory:
    key = str(raw_category or "").strip().lower()
    if key in _CATEGORY_LOOKUP:
        return _CATEGORY_LOOKUP[key]
    if key in _CATEGORY_ALIASES:
        return _CATEGORY_ALIASES[key]
    return TicketCategory.OTHER


def _normalize_priority(raw_priority: Any) -> TicketPriority:
    key = str(raw_priority or "").strip().lower()
    return _PRIORITY_LOOKUP.get(key, TicketPriority.MEDIUM)


def _normalize_suggested_ticket(
    raw_ticket: Any, ticket_recommended: bool
) -> Optional[SuggestedTicketPayload]:
    if not ticket_recommended or not isinstance(raw_ticket, dict):
        return None

    title = str(raw_ticket.get("title") or "").strip()
    description = str(raw_ticket.get("description") or "").strip()
    if len(title) < 3 or len(description) < 5:
        return None

    return SuggestedTicketPayload(
        title=title[:200],
        description=description[:5000],
        category=_normalize_category(raw_ticket.get("category")),
        priority=_normalize_priority(raw_ticket.get("priority")),
    )


def _extract_memory_observations(
    raw_obs: Any,
) -> tuple[Optional[str], list[str], list[str]]:
    """Safely extract structured device/attempt observations returned by Groq."""
    if not isinstance(raw_obs, dict):
        return None, [], []
    raw_env = raw_obs.get("known_device_or_environment")
    known_env = str(raw_env).strip()[:300] if raw_env is not None and str(raw_env).strip() else None
    if known_env and known_env.lower() in {"null", "none", "unknown", "n/a"}:
        known_env = None
    failed = _normalize_str_list(raw_obs.get("confirmed_failed_steps"))[:6]
    resolved = _normalize_str_list(raw_obs.get("confirmed_resolved_steps"))[:6]
    return known_env, failed, resolved


def _sanitize_reply(
    reply: str,
    follow_up_questions: list[str],
    troubleshooting_steps: list[str],
    allowed_ticket_codes: set[str],
    ticket_recommended: bool,
) -> str:
    """Prevent invented ticket codes/claims and keep persisted reply self-contained."""
    text = reply.strip()

    def _replace_unverified_code(match: re.Match[str]) -> str:
        code = match.group(0).upper()
        if code in allowed_ticket_codes:
            return match.group(0)
        return "[pending confirmation]"

    text = _TICKET_CODE_PATTERN.sub(_replace_unverified_code, text)

    if not allowed_ticket_codes and _CREATED_CLAIM_PATTERN.search(text):
        text = _CREATED_CLAIM_PATTERN.sub(
            "I can prepare a support ticket draft for your confirmation", text
        )

    if troubleshooting_steps and not any(step[:20].lower() in text.lower() for step in troubleshooting_steps):
        formatted_steps = "\n".join(
            f"{idx}. {step}" for idx, step in enumerate(troubleshooting_steps, start=1)
        )
        text = f"{text}\n\nTroubleshooting steps:\n{formatted_steps}"

    if follow_up_questions and "?" not in text:
        formatted_questions = "\n".join(f"- {q}" for q in follow_up_questions)
        text = f"{text}\n\nFollow-up questions:\n{formatted_questions}"

    if ticket_recommended and "confirm" not in text.lower():
        text = (
            f"{text}\n\nPlease review the suggested ticket details and confirm if "
            "you would like me to create this support ticket."
        )

    return text


def generate_troubleshooting_reply(
    user: User,
    history: list[Message],
    latest_user_content: str,
    linked_tickets: Optional[list[Ticket]] = None,
    recalled_memories: Optional[list[str]] = None,
) -> AITroubleshootingResult:
    """Call Groq LLM to generate a structured IT troubleshooting turn."""
    if not is_groq_configured():
        raise HTTPException(
            status_code=status.HTTP_503_SERVICE_UNAVAILABLE,
            detail="Groq AI service is not configured. Please set GROQ_API_KEY in .env.",
        )

    system_prompt = _build_system_prompt(
        user=user,
        linked_tickets=linked_tickets,
        recalled_memories=recalled_memories,
    )
    messages = _build_message_history(
        system_prompt=system_prompt,
        history=history,
        latest_user_content=latest_user_content,
    )
    allowed_codes = {t.ticket_code.upper() for t in (linked_tickets or [])}

    client = Groq(api_key=settings.GROQ_API_KEY.strip())
    completion = None
    used_model = ""
    last_not_found: Optional[Exception] = None

    for candidate in _candidate_models():
        try:
            completion = client.chat.completions.create(
                model=candidate,
                messages=messages,
                response_format={"type": "json_object"},
                temperature=0.3,
                max_tokens=1500,
            )
            used_model = candidate
            break
        except groq.NotFoundError as exc:
            logger.warning("Groq model %s unavailable (%s); trying fallback.", candidate, exc)
            last_not_found = exc
            continue
        except groq.AuthenticationError as exc:
            logger.error("Groq authentication error: %s", exc)
            raise HTTPException(
                status_code=status.HTTP_502_BAD_GATEWAY,
                detail="Groq API authentication failed. Please verify GROQ_API_KEY.",
            ) from exc
        except groq.RateLimitError as exc:
            logger.warning("Groq rate limit reached: %s", exc)
            raise HTTPException(
                status_code=status.HTTP_429_TOO_MANY_REQUESTS,
                detail="Groq API rate limit reached. Please retry shortly.",
            ) from exc
        except groq.APIConnectionError as exc:
            logger.error("Groq connection error: %s", exc)
            raise HTTPException(
                status_code=status.HTTP_502_BAD_GATEWAY,
                detail="Unable to reach Groq API service.",
            ) from exc
        except groq.APIError as exc:
            logger.error("Groq API error: %s", exc)
            raise HTTPException(
                status_code=status.HTTP_502_BAD_GATEWAY,
                detail="Groq API returned an unexpected error.",
            ) from exc

    if completion is None:
        raise HTTPException(
            status_code=status.HTTP_502_BAD_GATEWAY,
            detail=f"No supported Groq chat model was available ({last_not_found}).",
        )

    raw_content = (completion.choices[0].message.content or "").strip()
    if not raw_content:
        raise HTTPException(
            status_code=status.HTTP_502_BAD_GATEWAY,
            detail="Groq API returned an empty response.",
        )

    payload = _extract_json_payload(raw_content)
    if payload is None:
        sanitized = _sanitize_reply(
            reply=raw_content,
            follow_up_questions=[],
            troubleshooting_steps=[],
            allowed_ticket_codes=allowed_codes,
            ticket_recommended=False,
        )
        return AITroubleshootingResult(
            reply=sanitized,
            troubleshooting_stage=TroubleshootingStage.TROUBLESHOOTING,
            follow_up_questions=[],
            troubleshooting_steps=[],
            ticket_recommended=False,
            suggested_ticket=None,
            conversation_title=None,
            model_used=used_model,
        )

    follow_up_questions = _normalize_str_list(payload.get("follow_up_questions"))[:3]
    troubleshooting_steps = _normalize_str_list(payload.get("troubleshooting_steps"))[:4]
    known_environment, confirmed_failed_steps, confirmed_resolved_steps = (
        _extract_memory_observations(payload.get("memory_observations"))
    )
    raw_recommended = bool(payload.get("ticket_recommended", False))
    suggested_ticket = _normalize_suggested_ticket(
        payload.get("suggested_ticket"), raw_recommended
    )
    ticket_recommended = raw_recommended and suggested_ticket is not None
    stage = _normalize_stage(
        payload.get("troubleshooting_stage"),
        ticket_recommended=ticket_recommended,
        follow_up_questions=follow_up_questions,
        troubleshooting_steps=troubleshooting_steps,
    )

    raw_reply = str(payload.get("reply") or "").strip()
    if not raw_reply:
        raw_reply = "Could you share a bit more detail about the issue you are experiencing?"

    clean_reply = _sanitize_reply(
        reply=raw_reply,
        follow_up_questions=follow_up_questions,
        troubleshooting_steps=troubleshooting_steps,
        allowed_ticket_codes=allowed_codes,
        ticket_recommended=ticket_recommended,
    )

    raw_title = str(payload.get("conversation_title") or "").strip()
    conversation_title = raw_title[:200] if len(raw_title) >= 3 else None

    return AITroubleshootingResult(
        reply=clean_reply,
        troubleshooting_stage=stage,
        follow_up_questions=follow_up_questions,
        troubleshooting_steps=troubleshooting_steps,
        ticket_recommended=ticket_recommended,
        suggested_ticket=suggested_ticket,
        conversation_title=conversation_title,
        model_used=used_model,
        known_environment=known_environment,
        confirmed_failed_steps=confirmed_failed_steps,
        confirmed_resolved_steps=confirmed_resolved_steps,
    )
