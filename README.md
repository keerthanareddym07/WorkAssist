# WorkAssist – AI-Powered Enterprise Helpdesk System

WorkAssist is a full-stack, AI-powered enterprise IT helpdesk platform built with **React + Vite + Tailwind CSS**, **FastAPI + SQLAlchemy + SQLite**, **Groq LLM (`openai/gpt-oss-120b`)**, and **Hindsight Persistent Memory**.

Employees get guided, multi-turn AI troubleshooting that remembers prior sessions (when Hindsight is connected) and creates real support tickets **only after explicit confirmation**. Administrators and IT support agents get a dedicated operations console with live Recharts analytics, ticket triage, agent assignment, internal-only notes, and an employee directory.

---

## Key Features

### Employee Portal (`/login`, `/register`, `/employee/*`)
- **JWT Authentication & Registration**: Secure login and employee self-registration with bcrypt password hashing and role enforcement.
- **Employee Dashboard**: Real-time KPI summary (`Total`, `Open`, `Pending`, `Resolved`), recent tickets, quick AI troubleshooting launch topics, and live Hindsight connection status.
- **AI Troubleshooting Chatbot**:
  - Multi-turn structured troubleshooting powered by Groq (`openai/gpt-oss-120b` with fallback models).
  - Displays step-by-step troubleshooting instructions and clickable follow-up questions.
  - **Confirmation-Gated Ticketing**: Recommends a ticket draft (`title`, `category`, `priority`, `description`) that employees review and explicitly confirm before saving to SQLite.
  - **Anti-Hallucination Guardrails**: Sanitizes unverified ticket IDs and prevents false claims that a ticket was created before confirmation.
  - **Persistent Employee Memory (Hindsight)**: Recalls prior employee issues across conversations using isolated per-employee memory banks (`workassist-employee-<id>`), and displays a memory indicator only when genuine Hindsight memories are recalled.
- **Conversation History & Ticket Tracking**: Resume or delete past chat sessions (preserving linked tickets), search/filter personal tickets, view ticket updates (with internal admin notes strictly hidden), and inspect profile/memory bank status.

### Administrator Console (`/admin/login`, `/admin/*`)
- **Role-Based Access Control (RBAC)**: Strict backend (`require_admin`) and frontend (`ProtectedRoute`) enforcement blocking employees from all admin routes and APIs.
- **Analytics Dashboard (Recharts)**: Live KPI cards (`Total`, `Open`, `In Progress`, `Resolved`, `Critical`, `Employees`), 7-day ticket trend area chart, status distribution donut chart, and category breakdown bar chart.
- **Ticket Queue & Management**: Search by code/keyword, filter by status/priority/category, assign support agents, update status and priority, and add internal-only (`is_internal=true`) or public support notes.
- **Employee Directory**: Search and filter registered employees by name, email, or department with live ticket counts.

---

## Architecture Overview

```text
┌─────────────────────────────────────────────────────────────┐
│                    React + Vite Frontend                    │
│  Employee Portal (/employee/*)   Admin Console (/admin/*)   │
│  Tailwind CSS · Lucide Icons · Recharts · Axios (JWT)       │
└─────────────────────────────┬───────────────────────────────┘
                              │ HTTP / REST + Bearer JWT
                              ▼
┌─────────────────────────────────────────────────────────────┐
│                     FastAPI Backend                         │
│  Auth & RBAC · Tickets & Notes · Analytics · Chat Service   │
└──────┬──────────────────────┬───────────────────────┬───────┘
       │                      │                       │
       ▼                      ▼                       ▼
┌─────────────┐      ┌─────────────────┐     ┌──────────────────┐
│   SQLite    │      │    Groq API     │     │    Hindsight     │
│ SQLAlchemy  │      │ openai/gpt-oss- │     │  Retain & Recall │
│  5 Tables   │      │      120b       │     │ Per-Employee Bank│
└─────────────┘      └─────────────────┘     └──────────────────┘
```

### Project Structure

```text
WorkAssist/
├── .env.example                 # Environment variable template (copy to .env)
├── .gitignore
├── README.md
├── backend/
│   ├── app/
│   │   ├── api/                 # REST routers (auth, employees, tickets, analytics, chat, deps)
│   │   ├── core/                # Config & JWT/bcrypt security helpers
│   │   ├── models/              # SQLAlchemy ORM models (User, Ticket, Conversation, Message, TicketNote)
│   │   ├── schemas/             # Pydantic v2 request/response schemas
│   │   ├── services/            # Business logic (auth, tickets, analytics, chat, groq, hindsight)
│   │   ├── database.py          # SQLAlchemy engine & SQLite foreign key setup
│   │   ├── init_db.py           # Idempotent table creation & demo seeding
│   │   └── main.py              # FastAPI app, CORS, and health endpoints
│   ├── tests/                   # Pytest integration suite (12 tests)
│   ├── requirements.txt
│   └── workassist.db            # SQLite database (auto-initialized & seeded)
└── frontend/
    ├── src/
    │   ├── components/          # ProtectedRoute, StatCard, StatusBadge, Loading/Empty/Error UI
    │   ├── context/             # AuthContext (JWT session & role state)
    │   ├── layouts/             # EmployeeLayout & AdminLayout navigation shells
    │   ├── pages/
    │   │   ├── auth/            # LoginPage & RegisterPage
    │   │   ├── employee/        # Dashboard, Chat, Conversations, Tickets, TicketDetail, Profile
    │   │   └── admin/           # AdminLogin, Dashboard (Recharts), Tickets, TicketDetail, Employees
    │   ├── services/            # Axios client & API modules
    │   ├── utils/               # Constants & formatting helpers
    │   ├── App.jsx              # Route definitions & role-based redirects
    │   └── main.jsx
    ├── package.json
    └── vite.config.js
```

---

## Prerequisites

- **Python** 3.10+
- **Node.js** 18+ and **npm**
- **Groq API Key** (for live AI troubleshooting; free tier available at <https://console.groq.com/keys>)
- *(Optional)* **Hindsight Service** (local Docker/server at `http://localhost:8888` or Hindsight Cloud API credentials)

---

## Installation Instructions

1. **Clone or open the repository**:
   ```bash
   cd WorkAssist
   ```

2. **Configure environment variables**:
   Copy `.env.example` to `.env` in the repository root and set your `GROQ_API_KEY`:
   ```bash
   cp .env.example .env
   ```
   *(On Windows PowerShell: `Copy-Item .env.example .env`)*

3. **Install Backend Dependencies**:
   ```bash
   cd backend
   python -m venv venv
   ```
   Activate the virtual environment:
   - **Windows PowerShell**: `.\venv\Scripts\Activate.ps1` (or invoke `.\venv\Scripts\python.exe` directly)
   - **macOS / Linux**: `source venv/bin/activate`

   Install packages and initialize the database:
   ```bash
   pip install -r requirements.txt
   python -m app.init_db
   ```

4. **Install Frontend Dependencies**:
   ```bash
   cd ../frontend
   npm install
   ```
   *(Note: If Windows PowerShell blocks `npm.ps1` execution policy, use `npm.cmd install`.)*

---

## Running the Application Locally

Start the backend and frontend in two separate terminals:

### 1. Start the Backend (FastAPI on port `8000`)
```powershell
cd C:\WorkAssist\backend
.\venv\Scripts\python.exe -m uvicorn app.main:app --reload --port 8000
```
- Backend API: <http://localhost:8000>
- Interactive Swagger Docs: <http://localhost:8000/docs>
- Health Check: <http://localhost:8000/api/health>

### 2. Start the Frontend (Vite React App on port `5173`)
```powershell
cd C:\WorkAssist\frontend
npm.cmd run dev -- --port 5173
```
*(Or `npm run dev` on macOS/Linux/unrestricted PowerShell)*
- Frontend URL: <http://localhost:5173>

---

## Environment Variables

Configured in root `.env` (see `.env.example`):

| Variable | Default | Description |
| :--- | :--- | :--- |
| `APP_NAME` | `WorkAssist` | Application name |
| `APP_ENV` | `development` | Runtime environment |
| `BACKEND_PORT` | `8000` | FastAPI server port |
| `FRONTEND_URL` | `http://localhost:5173` | Allowed frontend origin for CORS |
| `DATABASE_URL` | `sqlite:///./workassist.db` | SQLAlchemy database connection URL |
| `JWT_SECRET_KEY` | *(dev placeholder)* | Signing secret for JWT tokens (replace in production) |
| `JWT_ALGORITHM` | `HS256` | JWT signing algorithm |
| `ACCESS_TOKEN_EXPIRE_MINUTES` | `480` | JWT expiration window (8 hours) |
| `GROQ_API_KEY` | *(required for AI chat)* | Groq API key from <https://console.groq.com/keys> |
| `GROQ_MODEL` | `openai/gpt-oss-120b` | Primary Groq model (falls back to `openai/gpt-oss-20b`, `qwen/qwen3.8-27b` if unavailable) |
| `HINDSIGHT_BASE_URL` | `http://localhost:8888` | Hindsight server URL (`http://localhost:8888` local or `https://api.hindsight.vectorize.io` cloud) |
| `HINDSIGHT_API_KEY` | *(empty)* | API key for Hindsight Cloud (not required for local server) |
| `HINDSIGHT_TIMEOUT_SECONDS` | `5.0` | Timeout for Hindsight HTTP requests |
| `HINDSIGHT_ENABLED` | `true` | Enable/disable Hindsight Retain & Recall integration |

Optional frontend variable in `frontend/.env`:
- `VITE_API_URL` (defaults to `http://localhost:8000`)

---

## Demo Accounts

Seeded automatically by `backend/app/init_db.py`:

| Role | Name | Email | Password | Department |
| :--- | :--- | :--- | :--- | :--- |
| Employee | Alex Rivera | `alex.employee@workassist.com` | `Employee@123` | Software Engineering |
| Employee | Sarah Chen | `sarah.employee@workassist.com` | `Employee@123` | Finance |
| Admin / Agent | Priya Sharma | `admin@workassist.com` | `Admin@123` | IT Operations |
| Admin / Agent | Marcus Vance | `support@workassist.com` | `Admin@123` | Network & Security |

*(The login pages also include one-click demo account fill cards for fast hackathon demonstrations.)*

---

## API Endpoint Reference

### Health
- `GET /` — Service status & version
- `GET /health` & `GET /api/health` — Health check (`groq_configured`, `groq_model`, `hindsight_base_url`)

### Authentication (`/api/auth`)
- `POST /api/auth/register` — Register a new employee account (returns JWT + user)
- `POST /api/auth/login` — Authenticate employee or admin (returns JWT + user)
- `GET /api/auth/me` — Return authenticated user profile

### Employees (`/api/employees`)
- `GET /api/employees/profile` — Current user profile
- `GET /api/employees/dashboard` — Employee KPI counts & 5 most recent tickets
- `GET /api/employees/tickets` — Employee's ticket history (`search`, `category`, `status`, `priority`)
- `GET /api/employees` *(Admin only)* — List all registered employees
- `GET /api/employees/admins` *(Admin only)* — List active admins/support agents for assignment

### Tickets & Notes (`/api/tickets`)
- `POST /api/tickets` — Create a ticket directly
- `GET /api/tickets` — List tickets (own tickets for employees; all tickets for admins; supports `search`, `category`, `status`, `priority`)
- `GET /api/tickets/{ticket_id}` — Ticket detail (internal notes filtered out for employees)
- `PATCH /api/tickets/{ticket_id}` *(Admin only)* — Update `status`, `priority`, or `assigned_admin_id`
- `PATCH /api/tickets/{ticket_id}/status` *(Admin only)* — Update ticket status
- `PATCH /api/tickets/{ticket_id}/assign` *(Admin only)* — Assign/unassign support agent
- `POST /api/tickets/{ticket_id}/notes` *(Admin only)* — Add internal or public support note
- `GET /api/tickets/{ticket_id}/notes` — List visible notes for a ticket

### AI Chat & Persistent Memory (`/api/chat`)
- `GET /api/chat/memory/status` — Live Hindsight reachability probe & employee `bank_id`
- `POST /api/chat/conversations` — Create conversation & recall Hindsight context
- `GET /api/chat/conversations` — List employee's conversations
- `GET /api/chat/conversations/{conversation_id}` — Load messages & linked tickets
- `DELETE /api/chat/conversations/{conversation_id}` — Delete conversation (unlinks tickets without deleting them)
- `POST /api/chat/conversations/{conversation_id}/messages` — Run Groq AI troubleshooting, persist turn, retain to Hindsight
- `POST /api/chat/conversations/{conversation_id}/confirm-ticket` — Explicitly create a real ticket from a chat recommendation

### Admin Analytics (`/api/analytics`, *Admin only*)
- `GET /api/analytics/summary` — KPI summary (`total`, `open`, `in_progress`, `resolved`, `critical`, `total_employees`)
- `GET /api/analytics/by-category` — Ticket counts by category
- `GET /api/analytics/by-status` — Ticket counts by status
- `GET /api/analytics/trends?days=7` — Daily ticket creation trend for the past `N` days

---

## Testing Instructions

### Backend Tests (Pytest)
```powershell
cd C:\WorkAssist\backend
.\venv\Scripts\python.exe -m pytest -v
```
Covers:
- `tests/test_database.py` — SQLite schema, foreign key enforcement, idempotent demo seeding
- `tests/test_api_auth_tickets.py` — Registration, login, JWT, employee isolation, admin RBAC, notes visibility, analytics
- `tests/test_chat_groq.py` — Chat auth/ownership, multi-turn troubleshooting, confirmation-only ticketing, anti-hallucination guardrails
- `tests/test_hindsight_memory.py` — Hindsight Retain/Recall SDK integration, per-employee bank isolation, graceful degradation when unreachable

### Frontend Build Check
```powershell
cd C:\WorkAssist\frontend
npm.cmd run build
```

---

## Known Limitations & Hindsight Setup

1. **Hindsight Service (External Dependency)**:
   - The Hindsight Retain/Recall integration and isolated employee banks (`workassist-employee-<id>`) are implemented and verified against an official-wire-protocol Hindsight server in tests.
   - However, if no Hindsight server is running at `http://localhost:8888` (or no Hindsight Cloud `HINDSIGHT_API_KEY` is configured), Hindsight health probes report `Offline`, `used_memory` stays `false` (memory is never faked from SQLite), and ordinary Groq AI chat continues working normally.
   - **To enable live Hindsight persistent memory**:
     - **Option A (Local Docker)**: Run a Hindsight server listening on port `8888` and keep `HINDSIGHT_BASE_URL=http://localhost:8888` in `.env`.
     - **Option B (Hindsight Cloud)**: Set `HINDSIGHT_BASE_URL=https://api.hindsight.vectorize.io` and `HINDSIGHT_API_KEY=<your_key>` in `.env`, then restart the backend.

---

## Hackathon Demonstration Script (4-Member Beginner Team)

Total target time: **4–5 minutes**. Open two browser windows before starting (or use one window and sign out/in):
- **Window 1**: <http://localhost:5173/login> (Employee Portal)
- **Window 2**: <http://localhost:5173/admin/login> (Admin Console)

### Member 1 — Problem & Employee Onboarding (1 min)
- **Speak**: *"Enterprise employees waste hours searching for IT fixes or filing unclear tickets. WorkAssist solves this with guided AI troubleshooting and persistent employee memory."*
- **Action**: On `/login`, click **Alex Rivera** demo card → click **Sign In** → show the **Employee Dashboard** (welcome banner, live ticket counts `Total`, `Open`, `Pending`, `Resolved`, and recent tickets).

### Member 2 — Guided AI Troubleshooting & Confirmation-Gated Ticketing (1.5 min)
- **Speak**: *"Instead of immediately dumping a blank form on the employee, our Groq-powered AI troubleshoots first and never invents fake ticket IDs."*
- **Action**:
  1. Click **Start AI Troubleshooting**.
  2. Type: `"My Cisco AnyConnect VPN keeps dropping every 10 minutes on Windows 11 Wi-Fi."` and send.
  3. Point out the structured **Follow-up Questions** and **Troubleshooting Steps**.
  4. Reply: `"I already restarted my laptop and router and still get a DTLS handshake timeout. Please create a ticket."`
  5. When the **Ticket Recommendation** card appears, show that the employee reviews/edits Category & Priority and clicks **Confirm & Create Ticket**.
  6. Point out the real database ticket ID (e.g., `WA-1006`) and click **View Ticket** to show it saved in **My Tickets**.

### Member 3 — Admin Triage, Recharts Analytics & Internal Notes Privacy (1.5 min)
- **Speak**: *"On the operations side, IT support agents get live analytics and private triage tools that employees can never access."*
- **Action**:
  1. Open `/admin/login`, click **Priya Sharma** → **Sign In**.
  2. Show the **Analytics Dashboard** (KPI cards + 7-Day Trend, Status Donut, and Category Bar charts via Recharts).
  3. Open **Ticket Queue**, click the newly created ticket (`WA-1006`).
  4. Assign it to **Marcus Vance**, change Status to **In Progress**, click **Save Ticket Updates**.
  5. Add an **Internal Note** (keep *"Internal note (strictly hidden from employee)"* checked) → click **Add Note**.
  6. Switch back to Alex's Employee Ticket Detail page and refresh: show that status updated to **In Progress** and the internal note is completely hidden from the employee.

### Member 4 — Persistent Memory Architecture & Wrap-Up (1 min)
- **Speak**: *"Our key differentiator is per-employee persistent memory via Hindsight (`workassist-employee-<id>`), plus strict RBAC isolation."*
- **Action**:
  1. Open **My Profile** on the Employee Portal to show the isolated Hindsight Memory Bank ID (`workassist-employee-1`) and honest connection status indicator.
  2. *(If Hindsight is running locally/cloud during demo)*: Start a second AI chat about VPN disconnects and highlight the **Hindsight Memory Recalled** badge referencing the earlier session!
  3. *(If Hindsight is offline)*: Explain that WorkAssist gracefully degrades to standard Groq troubleshooting without faking memory, and is ready to connect to Hindsight on port `8888` or Hindsight Cloud.
