"""Integration tests for Phase 6: Hindsight persistent memory, bank isolation, and graceful fallback."""

from http.server import BaseHTTPRequestHandler, ThreadingHTTPServer
import json
import socket
import sys
from pathlib import Path
import threading
from types import SimpleNamespace
import urllib.parse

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
from app.services import groq_service, hindsight_service  # noqa: E402


def _make_hindsight_handler(banks_store: dict[str, list[dict]]):
    class _HindsightHandler(BaseHTTPRequestHandler):
        def log_message(self, format, *args):  # noqa: A002
            return

        def _send_json(self, status_code: int, payload: dict) -> None:
            body = json.dumps(payload).encode("utf-8")
            self.send_response(status_code)
            self.send_header("Content-Type", "application/json")
            self.send_header("Content-Length", str(len(body)))
            self.end_headers()
            self.wfile.write(body)

        def do_GET(self):  # noqa: N802
            if self.path == "/version":
                self._send_json(
                    200,
                    {
                        "api_version": "0.4.0-test",
                        "features": {
                            "observations": True,
                            "mcp": False,
                            "worker": True,
                            "bank_config_api": True,
                            "bank_llm_health": True,
                            "file_upload_api": False,
                            "document_export_api": False,
                            "document_import_api": False,
                            "knowledge_banks": False,
                            "audit_log": False,
                            "llm_trace": False,
                            "store_document_text": True,
                        },
                    },
                )
                return
            self._send_json(404, {"detail": "Not found"})

        def do_POST(self):  # noqa: N802
            length = int(self.headers.get("Content-Length", "0"))
            raw = self.rfile.read(length).decode("utf-8") if length else "{}"
            body = json.loads(raw)

            parsed = urllib.parse.urlparse(self.path)
            parts = [p for p in parsed.path.split("/") if p]
            # Expected: ['v1', 'default', 'banks', '{bank_id}', 'memories']
            # or ['v1', 'default', 'banks', '{bank_id}', 'memories', 'recall']
            if len(parts) >= 5 and parts[:3] == ["v1", "default", "banks"] and parts[4] == "memories":
                bank_id = urllib.parse.unquote(parts[3])
                if len(parts) == 5:
                    items = body.get("items", [])
                    bucket = banks_store.setdefault(bank_id, [])
                    for idx, item in enumerate(items, start=len(bucket) + 1):
                        content = item.get("content", "")
                        if isinstance(content, list):
                            content = " ".join(
                                b.get("text", "") for b in content if isinstance(b, dict)
                            )
                        bucket.append(
                            {
                                "id": f"{bank_id}-mem-{idx}",
                                "text": str(content),
                                "type": "experience",
                                "context": item.get("context"),
                            }
                        )
                    self._send_json(
                        200,
                        {
                            "success": True,
                            "bank_id": bank_id,
                            "items_count": len(items),
                            "async": False,
                        },
                    )
                    return

                if len(parts) == 6 and parts[5] == "recall":
                    if bank_id not in banks_store:
                        self._send_json(404, {"detail": "Bank not found"})
                        return
                    query = str(body.get("query", "")).lower()
                    tokens = [t for t in query.split() if len(t) > 2]
                    bucket = banks_store[bank_id]
                    matched = [
                        item
                        for item in bucket
                        if not tokens or any(tok in item["text"].lower() for tok in tokens)
                    ]
                    if not matched:
                        matched = bucket[-3:]
                    self._send_json(200, {"results": matched})
                    return

            self._send_json(404, {"detail": "Unknown Hindsight endpoint"})

    return _HindsightHandler


@pytest.fixture()
def hindsight_server():
    """Run an isolated in-process HTTP server matching official hindsight-client wire format."""
    banks_store: dict[str, list[dict]] = {}
    handler_cls = _make_hindsight_handler(banks_store)
    server = ThreadingHTTPServer(("127.0.0.1", 0), handler_cls)
    thread = threading.Thread(target=server.serve_forever, daemon=True)
    thread.start()
    host, port = server.server_address
    yield f"http://{host}:{port}", banks_store
    server.shutdown()
    server.server_close()


@pytest.fixture()
def memory_client(tmp_path):
    """Provide a FastAPI TestClient wired to an isolated seeded SQLite DB."""
    db_file = tmp_path / "test_hindsight.db"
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
        yield client
    app.dependency_overrides.clear()
    test_engine.dispose()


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


def _login(client: TestClient, email: str, password: str) -> dict:
    resp = client.post("/api/auth/login", json={"email": email, "password": password})
    assert resp.status_code == 200, resp.text
    return resp.json()


def test_hindsight_retain_recall_and_bank_isolation_across_conversations(
    memory_client: TestClient, hindsight_server, monkeypatch
):
    """Verify real Hindsight SDK Retain/Recall, Groq injection, and employee bank isolation."""
    base_url, banks_store = hindsight_server
    monkeypatch.setattr(settings, "HINDSIGHT_BASE_URL", base_url)
    monkeypatch.setattr(settings, "HINDSIGHT_API_KEY", "")
    monkeypatch.setattr(settings, "HINDSIGHT_ENABLED", True)
    monkeypatch.setattr(settings, "HINDSIGHT_TIMEOUT_SECONDS", 3.0)

    fake_groq = _FakeGroqClient(
        [
            {
                "reply": "Let's check your VPN certificate on Windows 11. Please confirm if you want a ticket.",
                "troubleshooting_stage": "ready_for_ticket",
                "follow_up_questions": [],
                "troubleshooting_steps": ["Verify Cisco AnyConnect certificate store."],
                "ticket_recommended": True,
                "suggested_ticket": {
                    "title": "Cisco AnyConnect VPN certificate timeout on Windows 11",
                    "description": "VPN fails to connect after laptop wakes from sleep.",
                    "category": "Network",
                    "priority": "High",
                },
                "conversation_title": "VPN Certificate Timeout",
            },
            {
                "reply": "I see from your previous VPN session that your Windows 11 Cisco AnyConnect certificate was flagged. Let's check if ticket WA-1006 resolved it.",
                "troubleshooting_stage": "troubleshooting",
                "follow_up_questions": ["Are you still seeing the same certificate error?"],
                "troubleshooting_steps": ["Reconnect Cisco AnyConnect after certificate sync."],
                "ticket_recommended": False,
                "suggested_ticket": None,
                "conversation_title": "Follow-up VPN Check",
            },
            {
                "reply": "Happy to help with your VPN connection. Which VPN client are you using?",
                "troubleshooting_stage": "gathering_info",
                "follow_up_questions": ["Which VPN client are you using?"],
                "troubleshooting_steps": [],
                "ticket_recommended": False,
                "suggested_ticket": None,
                "conversation_title": "VPN Connection Help",
            },
        ]
    )
    monkeypatch.setattr(settings, "GROQ_API_KEY", "test-groq-key")
    monkeypatch.setattr(groq_service, "Groq", lambda api_key: fake_groq)

    alex_auth = _login(memory_client, "alex.employee@workassist.com", "Employee@123")
    alex_headers = {"Authorization": f"Bearer {alex_auth['access_token']}"}
    alex_id = alex_auth["user"]["id"]

    sarah_auth = _login(memory_client, "sarah.employee@workassist.com", "Employee@123")
    sarah_headers = {"Authorization": f"Bearer {sarah_auth['access_token']}"}
    sarah_id = sarah_auth["user"]["id"]

    # 1. Verify /api/chat/memory/status reports live connectivity and isolated bank_id
    status_resp = memory_client.get("/api/chat/memory/status", headers=alex_headers)
    assert status_resp.status_code == 200
    status_data = status_resp.json()
    assert status_data["reachable"] is True
    assert status_data["api_version"] == "0.4.0-test"
    assert status_data["bank_id"] == f"workassist-employee-{alex_id}"

    # 2. Alex starts Conversation 1 (bank doesn't exist yet -> used_memory must be False)
    conv1 = memory_client.post(
        "/api/chat/conversations",
        headers=alex_headers,
        json={"title": "New Support Chat"},
    )
    assert conv1.status_code == 201
    c1_data = conv1.json()
    assert c1_data["used_memory"] is False
    assert c1_data["memory_summary"] is None
    assert c1_data["recalled_memories"] == []

    # 3. Alex sends message -> Groq runs, then Hindsight retains context in Alex's bank
    turn1 = memory_client.post(
        f"/api/chat/conversations/{c1_data['id']}/messages",
        headers=alex_headers,
        json={"content": "My Cisco AnyConnect VPN fails on Windows 11 after sleep."},
    )
    assert turn1.status_code == 200
    t1_data = turn1.json()
    assert t1_data["used_memory"] is False
    assert t1_data["assistant_message"]["used_memory"] is False
    assert len(banks_store[f"workassist-employee-{alex_id}"]) == 1

    # 4. Alex confirms ticket creation -> confirmed ticket is also retained in Alex's bank
    confirm = memory_client.post(
        f"/api/chat/conversations/{c1_data['id']}/confirm-ticket",
        headers=alex_headers,
        json=t1_data["suggested_ticket"],
    )
    assert confirm.status_code == 201
    assert confirm.json()["ticket"]["ticket_code"] == "WA-1006"
    assert len(banks_store[f"workassist-employee-{alex_id}"]) == 2

    # 5. Alex starts a NEW Conversation 2 -> Hindsight recalls prior VPN memories on start
    conv2 = memory_client.post(
        "/api/chat/conversations",
        headers=alex_headers,
        json={"title": "VPN issue returned"},
    )
    assert conv2.status_code == 201
    c2_data = conv2.json()
    assert c2_data["used_memory"] is True
    assert c2_data["memory_summary"] is not None
    assert len(c2_data["recalled_memories"]) >= 1
    assert any("Cisco AnyConnect" in m for m in c2_data["recalled_memories"])

    # 6. Alex chats in Conversation 2 -> memory injected into Groq + persisted on Message
    turn2 = memory_client.post(
        f"/api/chat/conversations/{c2_data['id']}/messages",
        headers=alex_headers,
        json={"content": "The VPN certificate error happened again today."},
    )
    assert turn2.status_code == 200
    t2_data = turn2.json()
    assert t2_data["used_memory"] is True
    assert t2_data["memory_summary"] is not None
    assert t2_data["assistant_message"]["used_memory"] is True
    assert t2_data["assistant_message"]["memory_summary"] is not None

    groq_system_prompt = fake_groq.completions.calls[1]["messages"][0]["content"]
    assert "Recalled persistent Hindsight memories" in groq_system_prompt
    assert "Cisco AnyConnect" in groq_system_prompt

    # Verify persistence in DB via GET conversation detail
    c2_detail = memory_client.get(
        f"/api/chat/conversations/{c2_data['id']}", headers=alex_headers
    ).json()
    assert c2_detail["messages"][1]["used_memory"] is True
    assert c2_detail["messages"][1]["memory_summary"] is not None

    # 7. Employee Isolation: Sarah starts a VPN conversation and MUST NOT see Alex's memories
    sarah_conv = memory_client.post(
        "/api/chat/conversations",
        headers=sarah_headers,
        json={"title": "VPN connection problem"},
    )
    assert sarah_conv.status_code == 201
    sc_data = sarah_conv.json()
    assert sc_data["used_memory"] is False
    assert sc_data["memory_summary"] is None
    assert sc_data["recalled_memories"] == []

    sarah_turn = memory_client.post(
        f"/api/chat/conversations/{sc_data['id']}/messages",
        headers=sarah_headers,
        json={"content": "My VPN is disconnecting."},
    )
    assert sarah_turn.status_code == 200
    st_data = sarah_turn.json()
    assert st_data["used_memory"] is False
    assert st_data["assistant_message"]["used_memory"] is False
    assert st_data["assistant_message"]["memory_summary"] is None

    sarah_system_prompt = fake_groq.completions.calls[2]["messages"][0]["content"]
    assert "Recalled persistent Hindsight memories" not in sarah_system_prompt
    assert f"workassist-employee-{sarah_id}" in banks_store
    assert all(
        "Alex Rivera" not in item["text"]
        for item in banks_store[f"workassist-employee-{sarah_id}"]
    )


def test_hindsight_unavailable_degrades_gracefully_without_sqlite_simulation(
    memory_client: TestClient, monkeypatch
):
    """Verify unreachable Hindsight never breaks Groq chat and never simulates memory from SQLite."""
    # Find an unused local port that refuses connections immediately
    with socket.socket(socket.AF_INET, socket.SOCK_STREAM) as sock:
        sock.bind(("127.0.0.1", 0))
        closed_port = sock.getsockname()[1]

    monkeypatch.setattr(settings, "HINDSIGHT_BASE_URL", f"http://127.0.0.1:{closed_port}")
    monkeypatch.setattr(settings, "HINDSIGHT_API_KEY", "")
    monkeypatch.setattr(settings, "HINDSIGHT_ENABLED", True)
    monkeypatch.setattr(settings, "HINDSIGHT_TIMEOUT_SECONDS", 1.5)

    fake_groq = _FakeGroqClient(
        [
            {
                "reply": "Let's troubleshoot your Outlook issue. Are you on Windows or macOS?",
                "troubleshooting_stage": "gathering_info",
                "follow_up_questions": ["Are you on Windows or macOS?"],
                "troubleshooting_steps": [],
                "ticket_recommended": False,
                "suggested_ticket": None,
                "conversation_title": "Outlook Startup Crash",
            },
            {
                "reply": "Let's look into your Outlook crash again. Which Office build are you using?",
                "troubleshooting_stage": "gathering_info",
                "follow_up_questions": ["Which Office build are you using?"],
                "troubleshooting_steps": [],
                "ticket_recommended": False,
                "suggested_ticket": None,
                "conversation_title": "Outlook Crash Follow-up",
            },
        ]
    )
    monkeypatch.setattr(settings, "GROQ_API_KEY", "test-groq-key")
    monkeypatch.setattr(groq_service, "Groq", lambda api_key: fake_groq)

    # Sarah already has a seeded conversation & messages in SQLite!
    sarah_auth = _login(memory_client, "sarah.employee@workassist.com", "Employee@123")
    sarah_headers = {"Authorization": f"Bearer {sarah_auth['access_token']}"}

    status_resp = memory_client.get("/api/chat/memory/status", headers=sarah_headers)
    assert status_resp.status_code == 200
    assert status_resp.json()["reachable"] is False

    # Turn in Conversation 1 succeeds despite Hindsight being unreachable
    conv1 = memory_client.post(
        "/api/chat/conversations",
        headers=sarah_headers,
        json={"title": "Excel Payroll Macro Crash"},
    )
    assert conv1.status_code == 201
    assert conv1.json()["used_memory"] is False
    assert conv1.json()["memory_summary"] is None

    turn1 = memory_client.post(
        f"/api/chat/conversations/{conv1.json()['id']}/messages",
        headers=sarah_headers,
        json={"content": "Outlook crashes on startup."},
    )
    assert turn1.status_code == 200
    assert turn1.json()["used_memory"] is False
    assert turn1.json()["assistant_message"]["used_memory"] is False
    assert turn1.json()["assistant_message"]["memory_summary"] is None

    # Starting Conversation 2 still MUST NOT simulate memory from Conversation 1 in SQLite
    conv2 = memory_client.post(
        "/api/chat/conversations",
        headers=sarah_headers,
        json={"title": "Outlook crashes on startup"},
    )
    assert conv2.status_code == 201
    assert conv2.json()["used_memory"] is False
    assert conv2.json()["memory_summary"] is None
    assert conv2.json()["recalled_memories"] == []

    turn2 = memory_client.post(
        f"/api/chat/conversations/{conv2.json()['id']}/messages",
        headers=sarah_headers,
        json={"content": "Outlook is still crashing on startup."},
    )
    assert turn2.status_code == 200
    assert turn2.json()["used_memory"] is False
    assert turn2.json()["assistant_message"]["used_memory"] is False
    assert turn2.json()["assistant_message"]["memory_summary"] is None
    assert (
        "Recalled persistent Hindsight memories"
        not in fake_groq.completions.calls[1]["messages"][0]["content"]
    )
    # Also ensure hindsight_service bank ID format is strictly per employee
    assert hindsight_service.get_employee_bank_id(99) == "workassist-employee-99"


def test_memory_aware_retention_distinguishes_device_failed_and_suggested_steps(
    memory_client: TestClient, hindsight_server, monkeypatch
):
    """Verify retained memory captures device/OS, confirmed failed steps, and unconfirmed suggestions separately."""
    base_url, banks_store = hindsight_server
    monkeypatch.setattr(settings, "HINDSIGHT_BASE_URL", base_url)
    monkeypatch.setattr(settings, "HINDSIGHT_API_KEY", "")
    monkeypatch.setattr(settings, "HINDSIGHT_ENABLED", True)
    monkeypatch.setattr(settings, "HINDSIGHT_TIMEOUT_SECONDS", 3.0)

    fake_groq = _FakeGroqClient(
        [
            {
                "reply": "Got it, on your HP laptop running Windows 11, let's test a focused driver check. Also, which floor or access point are you connected to?",
                "troubleshooting_stage": "troubleshooting",
                "follow_up_questions": ["Which office floor or meeting room are you in when it drops?"],
                "troubleshooting_steps": [
                    "Check Windows Device Manager for Intel Wi-Fi driver errors.",
                    "Disable Wi-Fi power saving under Adapter Power Management.",
                ],
                "ticket_recommended": False,
                "suggested_ticket": None,
                "memory_observations": {
                    "known_device_or_environment": "HP laptop, Windows 11",
                    "confirmed_failed_steps": [
                        "Forget and reconnect corporate Wi-Fi",
                        "Run ipconfig /flushdns",
                    ],
                    "confirmed_resolved_steps": [],
                },
                "conversation_title": "Office Wi-Fi Disconnecting",
            },
            {
                "reply": "Since forgetting Wi-Fi and flushing DNS already failed on your HP Windows 11 laptop, let's check if disabling 802.11ax power saving helps or whether you'd like to open a Network ticket.",
                "troubleshooting_stage": "ready_for_ticket",
                "follow_up_questions": [],
                "troubleshooting_steps": [
                    "Disable Wi-Fi power saving under Adapter Power Management.",
                    "Check Event Viewer WLAN-AutoConfig logs for disconnect reason codes.",
                ],
                "ticket_recommended": True,
                "suggested_ticket": {
                    "title": "Recurring office Wi-Fi disconnects on HP Windows 11 laptop",
                    "description": "Office Wi-Fi drops repeatedly on HP Windows 11 laptop. Reconnecting Wi-Fi and flushing DNS failed.",
                    "category": "Network",
                    "priority": "High",
                },
                "memory_observations": {
                    "known_device_or_environment": "HP laptop, Windows 11",
                    "confirmed_failed_steps": [
                        "Forget and reconnect corporate Wi-Fi",
                        "Run ipconfig /flushdns",
                    ],
                    "confirmed_resolved_steps": [],
                },
                "conversation_title": "Office Wi-Fi Follow-up",
            },
        ]
    )
    monkeypatch.setattr(settings, "GROQ_API_KEY", "test-groq-key")
    monkeypatch.setattr(groq_service, "Groq", lambda api_key: fake_groq)

    alex_auth = _login(memory_client, "alex.employee@workassist.com", "Employee@123")
    alex_headers = {"Authorization": f"Bearer {alex_auth['access_token']}"}
    alex_id = alex_auth["user"]["id"]

    sarah_auth = _login(memory_client, "sarah.employee@workassist.com", "Employee@123")
    sarah_headers = {"Authorization": f"Bearer {sarah_auth['access_token']}"}

    # Conversation 1: Alex reports HP laptop + Windows 11 and failed steps
    conv1 = memory_client.post(
        "/api/chat/conversations",
        headers=alex_headers,
        json={"title": "Office Wi-Fi Disconnecting"},
    ).json()

    t1 = memory_client.post(
        f"/api/chat/conversations/{conv1['id']}/messages",
        headers=alex_headers,
        json={
            "content": (
                "My office Wi-Fi keeps disconnecting on my HP laptop with Windows 11. "
                "I already tried forgetting the Wi-Fi network and running ipconfig /flushdns, and both failed."
            )
        },
    )
    assert t1.status_code == 200

    retained_entries = banks_store[f"workassist-employee-{alex_id}"]
    assert len(retained_entries) == 1
    retained_text = retained_entries[0]["text"]
    assert "Known device/environment: HP laptop, Windows 11" in retained_text
    assert "Confirmed failed troubleshooting steps (do NOT repeat blindly):" in retained_text
    assert "Forget and reconnect corporate Wi-Fi" in retained_text
    assert "AI suggested steps (NOT yet confirmed attempted by employee):" in retained_text

    # Conversation 2: Alex reports Wi-Fi still disconnecting; Hindsight recalls device & failed steps
    conv2 = memory_client.post(
        "/api/chat/conversations",
        headers=alex_headers,
        json={"title": "Office Wi-Fi Follow-up"},
    ).json()
    assert conv2["used_memory"] is True
    assert any("HP laptop, Windows 11" in m for m in conv2["recalled_memories"])

    t2 = memory_client.post(
        f"/api/chat/conversations/{conv2['id']}/messages",
        headers=alex_headers,
        json={"content": "My office Wi-Fi is still disconnecting."},
    )
    assert t2.status_code == 200
    t2_data = t2.json()
    assert t2_data["used_memory"] is True
    assert t2_data["requires_confirmation"] is True
    assert t2_data["ticket_recommended"] is True

    # Verify Groq system prompt explicitly enforces memory grounding and anti-repetition rules
    prompt_call_2 = fake_groq.completions.calls[1]["messages"][0]["content"]
    assert "HP laptop, Windows 11" in prompt_call_2
    assert "Confirmed failed troubleshooting steps" in prompt_call_2
    assert "AI suggested steps (NOT yet confirmed attempted by employee)" in prompt_call_2
    assert "do NOT ask the employee for them again" in prompt_call_2
    assert "NEVER fabricate prior attempts or assume an unconfirmed suggested step was completed" in prompt_call_2

    # Confirm no ticket was created before explicit employee confirmation
    all_alex_tickets = memory_client.get("/api/employees/tickets", headers=alex_headers).json()
    assert not any("Recurring office Wi-Fi disconnects" in t["title"] for t in all_alex_tickets)

    # Confirm ticket explicitly
    confirm = memory_client.post(
        f"/api/chat/conversations/{conv2['id']}/confirm-ticket",
        headers=alex_headers,
        json=t2_data["suggested_ticket"],
    )
    assert confirm.status_code == 201
    assert confirm.json()["ticket"]["ticket_code"] == "WA-1006"

    # Sarah still cannot recall Alex's HP laptop or Wi-Fi memories
    sarah_conv = memory_client.post(
        "/api/chat/conversations",
        headers=sarah_headers,
        json={"title": "Office Wi-Fi Disconnecting"},
    ).json()
    assert sarah_conv["used_memory"] is False
    assert sarah_conv["recalled_memories"] == []
