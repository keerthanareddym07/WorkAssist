"""Integration tests for Phase 4 REST APIs: Auth, RBAC, Tickets, Notes, and Analytics."""

import sys
from pathlib import Path

import pytest
from fastapi.testclient import TestClient
from sqlalchemy import create_engine, event
from sqlalchemy.orm import sessionmaker

BACKEND_DIR = Path(__file__).resolve().parents[1]
if str(BACKEND_DIR) not in sys.path:
    sys.path.insert(0, str(BACKEND_DIR))

from app.database import Base, get_db  # noqa: E402
from app.init_db import seed_demo_data  # noqa: E402
from app.main import app  # noqa: E402


@pytest.fixture()
def api_client(tmp_path):
    """Provide a FastAPI TestClient wired to an isolated seeded SQLite DB."""
    db_file = tmp_path / "test_api.db"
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


def _login(client: TestClient, email: str, password: str) -> dict:
    resp = client.post("/api/auth/login", json={"email": email, "password": password})
    assert resp.status_code == 200, resp.text
    return resp.json()


def test_register_login_and_me(api_client: TestClient):
    """Verify employee registration, duplicate rejection, login, and /me."""
    reg = api_client.post(
        "/api/auth/register",
        json={
            "full_name": "Jordan Lee",
            "email": "jordan.lee@workassist.com",
            "password": "Password@123",
            "department": "Design",
        },
    )
    assert reg.status_code == 201
    data = reg.json()
    assert data["user"]["role"] == "employee"
    token = data["access_token"]

    # Duplicate email must fail with 409
    dup = api_client.post(
        "/api/auth/register",
        json={
            "full_name": "Jordan Two",
            "email": "jordan.lee@workassist.com",
            "password": "Password@123",
        },
    )
    assert dup.status_code == 409

    # /me with token succeeds; without token returns 401
    me = api_client.get("/api/auth/me", headers={"Authorization": f"Bearer {token}"})
    assert me.status_code == 200
    assert me.json()["email"] == "jordan.lee@workassist.com"

    no_auth = api_client.get("/api/auth/me")
    assert no_auth.status_code == 401

    bad_login = api_client.post(
        "/api/auth/login",
        json={"email": "jordan.lee@workassist.com", "password": "wrong-password"},
    )
    assert bad_login.status_code == 401


def test_employee_dashboard_tickets_and_isolation(api_client: TestClient):
    """Verify employees only see own tickets and cannot view other employees' tickets."""
    alex_auth = _login(api_client, "alex.employee@workassist.com", "Employee@123")
    alex_headers = {"Authorization": f"Bearer {alex_auth['access_token']}"}

    dash = api_client.get("/api/employees/dashboard", headers=alex_headers)
    assert dash.status_code == 200
    dash_data = dash.json()
    assert dash_data["employee_name"] == "Alex Rivera"
    assert dash_data["total_tickets"] == 3

    # Create a new ticket as Alex
    created = api_client.post(
        "/api/tickets",
        headers=alex_headers,
        json={
            "title": "Laptop Wi-Fi drops repeatedly",
            "description": "Disconnects every 15 minutes on floor 3.",
            "category": "Network",
            "priority": "High",
        },
    )
    assert created.status_code == 201
    new_ticket = created.json()
    assert new_ticket["ticket_code"].startswith("WA-")
    assert new_ticket["status"] == "Open"

    # Alex's ticket list includes new ticket, excludes Sarah's WA-1003
    alex_tickets = api_client.get("/api/tickets", headers=alex_headers)
    assert alex_tickets.status_code == 200
    codes = {t["ticket_code"] for t in alex_tickets.json()}
    assert new_ticket["ticket_code"] in codes
    assert "WA-1003" not in codes

    # Searching by code works
    filtered = api_client.get(
        f"/api/tickets?search={new_ticket['ticket_code']}", headers=alex_headers
    )
    assert filtered.status_code == 200
    assert len(filtered.json()) == 1

    # Admin gets all tickets to find Sarah's ticket ID (WA-1003), then verify Alex gets 403
    admin_auth = _login(api_client, "admin@workassist.com", "Admin@123")
    admin_headers = {"Authorization": f"Bearer {admin_auth['access_token']}"}
    all_tickets = api_client.get("/api/tickets", headers=admin_headers).json()
    sarah_ticket = next(t for t in all_tickets if t["ticket_code"] == "WA-1003")

    forbidden = api_client.get(
        f"/api/tickets/{sarah_ticket['id']}", headers=alex_headers
    )
    assert forbidden.status_code == 403


def test_rbac_admin_ticket_management_notes_and_analytics(api_client: TestClient):
    """Verify RBAC blocks employees from admin endpoints and admin workflows persist."""
    alex_auth = _login(api_client, "alex.employee@workassist.com", "Employee@123")
    alex_headers = {"Authorization": f"Bearer {alex_auth['access_token']}"}

    admin_auth = _login(api_client, "admin@workassist.com", "Admin@123")
    admin_headers = {"Authorization": f"Bearer {admin_auth['access_token']}"}

    # Employee cannot hit admin analytics or update endpoints
    assert (
        api_client.get("/api/analytics/summary", headers=alex_headers).status_code == 403
    )
    assert api_client.get("/api/employees", headers=alex_headers).status_code == 403
    assert (
        api_client.patch(
            "/api/tickets/1",
            headers=alex_headers,
            json={"status": "Resolved"},
        ).status_code
        == 403
    )

    # Find Alex's open ticket WA-1005
    alex_tickets = api_client.get("/api/tickets", headers=alex_headers).json()
    target = next(t for t in alex_tickets if t["ticket_code"] == "WA-1005")

    # Admin updates status, priority, and assigns to Admin 1
    updated = api_client.patch(
        f"/api/tickets/{target['id']}",
        headers=admin_headers,
        json={
            "status": "In Progress",
            "priority": "High",
            "assigned_admin_id": admin_auth["user"]["id"],
        },
    )
    assert updated.status_code == 200
    assert updated.json()["status"] == "In Progress"
    assert updated.json()["priority"] == "High"
    assert updated.json()["assigned_admin_id"] == admin_auth["user"]["id"]

    # Convenience status & assign routes also work
    status_resp = api_client.patch(
        f"/api/tickets/{target['id']}/status",
        headers=admin_headers,
        json={"status": "Resolved"},
    )
    assert status_resp.status_code == 200
    assert status_resp.json()["status"] == "Resolved"

    # Admin adds an internal note; admin sees it, employee does NOT
    note_resp = api_client.post(
        f"/api/tickets/{target['id']}/notes",
        headers=admin_headers,
        json={"note": "Internal triage: verified GitHub SSO team invite.", "is_internal": True},
    )
    assert note_resp.status_code == 201

    admin_detail = api_client.get(
        f"/api/tickets/{target['id']}", headers=admin_headers
    ).json()
    assert len(admin_detail["notes"]) == 1

    alex_detail = api_client.get(
        f"/api/tickets/{target['id']}", headers=alex_headers
    ).json()
    assert len(alex_detail["notes"]) == 0

    # Admin analytics endpoints return valid real counts
    summary = api_client.get("/api/analytics/summary", headers=admin_headers)
    assert summary.status_code == 200
    assert summary.json()["total_tickets"] == 5
    assert summary.json()["total_employees"] == 2

    by_cat = api_client.get("/api/analytics/by-category", headers=admin_headers)
    assert by_cat.status_code == 200
    assert sum(item["count"] for item in by_cat.json()) == 5

    by_status = api_client.get("/api/analytics/by-status", headers=admin_headers)
    assert by_status.status_code == 200
    assert sum(item["count"] for item in by_status.json()) == 5

    trends = api_client.get("/api/analytics/trends?days=7", headers=admin_headers)
    assert trends.status_code == 200
    assert len(trends.json()) == 7
