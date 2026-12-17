"""Tests for Phase 5: Groq AI troubleshooting, chat APIs, and confirmation-gated tickets."""

import json
import sys
from pathlib import Path
from types import SimpleNamespace

import pytest
from fastapi.testclient import TestClient
from sqlalchemy import create_engine, event
from sqlalchemy.orm import sessionmaker

BACKEND_DIR = Path(__file__).resolve().parents[1]
if str(BACKEND_DIR) not in sys.path:
    sys.path.insert(0, str(BACKEND_DIR))

from app.core.config import settings  # noqa: E402
from app.database import Base, get_db  # noqa: E402
from app.init_db import seed_demo_data  # noqa: E402
from app.main import app  # noqa: E402
from app.models.ticket import Ticket  # noqa: E402
from app.services import groq_service  # noqa: E402


@pytest.fixture()
def chat_client(tmp_path):
    """Provide a FastAPI TestClient wired to an isolated seeded SQLite DB."""
    db_file = tmp_path / "test_chat.db"
    test_engine = create_engine(
        f"sqlite:///{db_file.as_posix()}",
        connect_args={"check_same_thread": False},
    )

    @event.listens_for(test_engine, "connect")
    def _set_fk(dbapi_conn, _record):
        cursor = dbapi_conn.cursor()
        cursor.execute("PRAGMA foreign_keys=ON")
        cursor.close()

    Base.metadata.create_all(bind=test_engine)
    TestingSession = sessionmaker(autocommit=False, autoflush=False, bind=test_engine)

    seed_session = TestingSession()
    seed_demo_data(seed_session)
    seed_session.close()

    def override_get_db():
        db = TestingSession()
        try:
            yield db
        finally:
            db.close()

    app.dependency_overrides[get_db] = override_get_db
    with TestClient(app) as client:
        yield client, TestingSession
    app.dependency_overrides.clear()
    test_engine.dispose()


def _login(client: TestClient, email: str, password: str) -> dict:
    resp = client.post("/api/auth/login", json={"email": email, "password": password})
    assert resp.status_code == 200, resp.text
    return resp.json()


class _FakeGroqCompletions:
    def __init__(self, payloads: list[dict]):
        self._payloads = list(payloads)
        self.calls: list[dict] = []

    def create(self, **kwargs):
        self.calls.append(kwargs)
        payload = self._payloads.pop(0)
        return SimpleNamespace(
            choices=[
                SimpleNamespace(
                    message=SimpleNamespace(content=json.dumps(payload)),
                    finish_reason="stop",
                )
            ]
        )


class _FakeGroqClient:
    def __init__(self, payloads: list[dict]):
        self.completions = _FakeGroqCompletions(payloads)
        self.chat = SimpleNamespace(completions=self.completions)


def test_chat_requires_auth_and_enforces_conversation_ownership(chat_client):
    """Verify unauthenticated requests return 401 and employees cannot access others' chats."""
    client, _ = chat_client

    assert client.get("/api/chat/conversations").status_code == 401
    assert client.post("/api/chat/conversations", json={"title": "Test"}).status_code == 401

    alex_auth = _login(client, "alex.employee@workassist.com", "Employee@123")
    alex_headers = {"Authorization": f"Bearer {alex_auth['access_token']}"}

    sarah_auth = _login(client, "sarah.employee@workassist.com", "Employee@123")
    sarah_headers = {"Authorization": f"Bearer {sarah_auth['access_token']}"}

    # Sarah sees her seeded conversation; Alex does not
    sarah_convs = client.get("/api/chat/conversations", headers=sarah_headers)
    assert sarah_convs.status_code == 200
    assert len(sarah_convs.json()) == 1
    sarah_conv_id = sarah_convs.json()[0]["id"]

    alex_convs = client.get("/api/chat/conversations", headers=alex_headers)
    assert alex_convs.status_code == 200
    assert len(alex_convs.json()) == 0

    # Alex cannot read, message, confirm ticket, or delete Sarah's conversation
    assert (
        client.get(f"/api/chat/conversations/{sarah_conv_id}", headers=alex_headers).status_code
        == 403
    )
    assert (
        client.post(
            f"/api/chat/conversations/{sarah_conv_id}/messages",
            headers=alex_headers,
            json={"content": "Hello"},
        ).status_code
        == 403
    )
    assert (
        client.post(
            f"/api/chat/conversations/{sarah_conv_id}/confirm-ticket",
            headers=alex_headers,
            json={
                "title": "Test title",
                "description": "Test description",
                "category": "Other",
                "priority": "Low",
            },
        ).status_code
        == 403
    )


def test_structured_troubleshooting_flow_and_confirmation_gated_ticket(
    chat_client, monkeypatch
):
    """Verify follow-up questions, steps, DB persistence, and confirmation-only ticket creation."""
    client, testing_session = chat_client

    fake_payloads = [
        {
            "reply": "I can help with your email issue. What email client are you using and what exact error appears?",
            "troubleshooting_stage": "gathering_info",
            "follow_up_questions": [
                "Are you using Outlook desktop or Outlook Web?",
                "What exact error message do you see?",
            ],
            "troubleshooting_steps": [],
            "ticket_recommended": False,
            "suggested_ticket": None,
            "conversation_title": "Outlook Login Failure",
        },
        {
            "reply": "Thanks! Please try clearing cached credentials and restarting Outlook, then let me know if it works.",
            "troubleshooting_stage": "troubleshooting",
            "follow_up_questions": [],
            "troubleshooting_steps": [
                "Close Outlook completely.",
                "Open Windows Credential Manager and remove cached MicrosoftOffice tokens.",
                "Reopen Outlook and sign in again.",
            ],
            "ticket_recommended": False,
            "suggested_ticket": None,
            "conversation_title": "Outlook Login Failure",
        },
        {
            "reply": "Since the issue persists after clearing credentials, I recommend opening a support ticket for IT review.",
            "troubleshooting_stage": "ready_for_ticket",
            "follow_up_questions": [],
            "troubleshooting_steps": [],
            "ticket_recommended": True,
            "suggested_ticket": {
                "title": "Outlook desktop authentication loop after password change",
                "description": "Employee cannot sign into Outlook desktop on Windows 11 even after clearing cached credentials.",
                "category": "Email",
                "priority": "High",
            },
            "conversation_title": "Outlook Login Failure",
        },
    ]
    fake_client = _FakeGroqClient(fake_payloads)
    monkeypatch.setattr(settings, "GROQ_API_KEY", "test-groq-key")
    monkeypatch.setattr(groq_service, "Groq", lambda api_key: fake_client)

    alex_auth = _login(client, "alex.employee@workassist.com", "Employee@123")
    alex_headers = {"Authorization": f"Bearer {alex_auth['access_token']}"}

    # 1. Start a new conversation
    conv_resp = client.post(
        "/api/chat/conversations",
        headers=alex_headers,
        json={"title": "New Support Chat"},
    )
    assert conv_resp.status_code == 201
    conv_id = conv_resp.json()["id"]

    # 2. Turn 1: gathering_info with follow-up questions (no ticket created)
    turn1 = client.post(
        f"/api/chat/conversations/{conv_id}/messages",
        headers=alex_headers,
        json={"content": "My email is not working today."},
    )
    assert turn1.status_code == 200, turn1.text
    t1 = turn1.json()
    assert t1["troubleshooting_stage"] == "gathering_info"
    assert len(t1["follow_up_questions"]) == 2
    assert t1["ticket_recommended"] is False
    assert t1["requires_confirmation"] is False
    assert t1["suggested_ticket"] is None
    assert t1["conversation_title"] == "Outlook Login Failure"

    # 3. Turn 2: troubleshooting steps (conversation history passed to Groq)
    turn2 = client.post(
        f"/api/chat/conversations/{conv_id}/messages",
        headers=alex_headers,
        json={"content": "Outlook desktop on Windows 11 keeps asking for my password."},
    )
    assert turn2.status_code == 200, turn2.text
    t2 = turn2.json()
    assert t2["troubleshooting_stage"] == "troubleshooting"
    assert len(t2["troubleshooting_steps"]) == 3
    assert t2["ticket_recommended"] is False
    # Verify prior history (system + user1 + assistant1 + user2 = 4 messages) was sent
    assert len(fake_client.completions.calls[1]["messages"]) == 4

    # 4. Turn 3: ready_for_ticket with suggested_ticket (still NOT created in DB!)
    turn3 = client.post(
        f"/api/chat/conversations/{conv_id}/messages",
        headers=alex_headers,
        json={"content": "I tried those steps and it still loops."},
    )
    assert turn3.status_code == 200, turn3.text
    t3 = turn3.json()
    assert t3["troubleshooting_stage"] == "ready_for_ticket"
    assert t3["ticket_recommended"] is True
    assert t3["requires_confirmation"] is True
    assert t3["suggested_ticket"]["category"] == "Email"
    assert t3["suggested_ticket"]["priority"] == "High"
    assert t3["assistant_message"]["suggested_ticket_json"] is not None

    # Verify NO new ticket exists in DB before explicit confirmation (5 seeded tickets)
    db = testing_session()
    assert db.query(Ticket).count() == 5
    db.close()

    # 5. Confirm ticket creation explicitly
    confirm_resp = client.post(
        f"/api/chat/conversations/{conv_id}/confirm-ticket",
        headers=alex_headers,
        json=t3["suggested_ticket"],
    )
    assert confirm_resp.status_code == 201, confirm_resp.text
    confirmed = confirm_resp.json()
    created_ticket = confirmed["ticket"]
    assert created_ticket["ticket_code"] == "WA-1006"
    assert created_ticket["conversation_id"] == conv_id
    assert created_ticket["status"] == "Open"
    assert "WA-1006" in confirmed["confirmation_message"]["content"]

    # 6. Conversation detail returns all 7 messages (3 user + 3 assistant + 1 system) and linked ticket
    detail = client.get(f"/api/chat/conversations/{conv_id}", headers=alex_headers)
    assert detail.status_code == 200
    detail_json = detail.json()
    assert len(detail_json["messages"]) == 7
    assert len(detail_json["linked_tickets"]) == 1
    assert detail_json["linked_tickets"][0]["ticket_code"] == "WA-1006"

    # 7. Deleting conversation preserves the real ticket (unlinks conversation_id)
    del_resp = client.delete(f"/api/chat/conversations/{conv_id}", headers=alex_headers)
    assert del_resp.status_code == 204
    ticket_resp = client.get(
        f"/api/tickets/{created_ticket['id']}", headers=alex_headers
    )
    assert ticket_resp.status_code == 200
    assert ticket_resp.json()["conversation_id"] is None


def test_anti_hallucination_guardrail_and_model_resolution(chat_client, monkeypatch):
    """Verify fake ticket IDs/claims from LLM output are sanitized and deprecated models resolve."""
    client, testing_session = chat_client

    assert groq_service.resolve_groq_model("llama-3.3-70b-versatile") == "openai/gpt-oss-120b"
    assert groq_service.resolve_groq_model("openai/gpt-oss-20b") == "openai/gpt-oss-20b"

    hallucinated_payload = [
        {
            "reply": "I have created ticket WA-9999 for your printer problem.",
            "troubleshooting_stage": "ready_for_ticket",
            "follow_up_questions": [],
            "troubleshooting_steps": [],
            "ticket_recommended": True,
            "suggested_ticket": {
                "title": "Office printer offline on 4th floor",
                "description": "Shared laser printer fails to accept print jobs over network.",
                "category": "Hardware",
                "priority": "Medium",
            },
            "conversation_title": "Printer Offline Issue",
        }
    ]
    fake_client = _FakeGroqClient(hallucinated_payload)
    monkeypatch.setattr(settings, "GROQ_API_KEY", "test-groq-key")
    monkeypatch.setattr(groq_service, "Groq", lambda api_key: fake_client)

    alex_auth = _login(client, "alex.employee@workassist.com", "Employee@123")
    alex_headers = {"Authorization": f"Bearer {alex_auth['access_token']}"}
    conv_id = client.post("/api/chat/conversations", headers=alex_headers).json()["id"]

    turn = client.post(
        f"/api/chat/conversations/{conv_id}/messages",
        headers=alex_headers,
        json={"content": "The 4th floor printer is offline."},
    )
    assert turn.status_code == 200
    content = turn.json()["assistant_message"]["content"]
    assert "WA-9999" not in content
    assert "created ticket" not in content.lower()
    assert "confirm" in content.lower()

    db = testing_session()
    assert db.query(Ticket).count() == 5
    db.close()


def test_missing_groq_key_returns_503_without_saving_orphan_messages(
    chat_client, monkeypatch
):
    """Verify unconfigured GROQ_API_KEY fails cleanly with 503 and leaves no orphan message."""
    client, _ = chat_client
    monkeypatch.setattr(settings, "GROQ_API_KEY", "your_groq_api_key_here")

    alex_auth = _login(client, "alex.employee@workassist.com", "Employee@123")
    alex_headers = {"Authorization": f"Bearer {alex_auth['access_token']}"}
    conv_id = client.post("/api/chat/conversations", headers=alex_headers).json()["id"]

    resp = client.post(
        f"/api/chat/conversations/{conv_id}/messages",
        headers=alex_headers,
        json={"content": "Laptop won't boot."},
    )
    assert resp.status_code == 503

    detail = client.get(f"/api/chat/conversations/{conv_id}", headers=alex_headers).json()
    assert len(detail["messages"]) == 0
