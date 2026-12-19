# WorkAssist – AI-Powered Enterprise Helpdesk System

**WorkAssist** is a full-stack, AI-powered IT helpdesk platform designed to make employee technical support easier, faster, and more organized.

It combines AI-powered troubleshooting with persistent employee memory. Employees can describe their technical issues, receive guided troubleshooting steps, and create support tickets only after reviewing and confirming the recommendation.

IT administrators and support agents can manage tickets, assign agents, track support activity, view analytics, and communicate with employees through a dedicated Admin Console.

## Live Demo

**Deployed Website:** https://workassist-seven.vercel.app

## The Problem We Address

In many application-based support systems, conversations focus on resolving a particular request. When employees contact IT support again, they may need to explain their device details, previous problems, and troubleshooting attempts again.

WorkAssist addresses this challenge in the employee IT support domain.

It uses **Hindsight Persistent Memory** to retain and retrieve relevant employee-specific information across conversations, when the Hindsight service is connected.

This helps provide continuity in IT support instead of repeatedly collecting the same information.

## Technology Stack

| Layer | Technologies |
|---|---|
| Frontend | React, Vite, Tailwind CSS |
| Backend | Python, FastAPI |
| Database | SQLite, SQLAlchemy |
| AI Model | Groq API – openai/gpt-oss-120b |
| Persistent Memory | Hindsight |
| Authentication | JWT, bcrypt |
| Analytics | Recharts |
| HTTP Communication | Axios |

## Key Features

### 1. Employee Portal

- Employee registration and secure login.
- JWT-based authentication.
- Employee dashboard with ticket statistics.
- Quick access to common IT support topics.
- Personal ticket history and tracking.
- Employee profile and memory-bank information.

### 2. AI-Powered Troubleshooting

- Multi-turn conversations powered by Groq.
- Guided, step-by-step troubleshooting instructions.
- Interactive follow-up questions.
- Support for common technical issues such as VPN, Wi-Fi, Outlook, software crashes, and account access.
- Fallback AI models when the primary model is unavailable.

### 3. Persistent Employee Memory – Hindsight

Hindsight provides the persistent memory layer for WorkAssist.

- Retains relevant information from employee support conversations.
- Retrieves previous issue details in new conversations.
- Uses separate memory banks for individual employees.
- Helps recall device information, operating systems, previous issues, and troubleshooting attempts.
- Displays a memory-recalled indicator only when genuine Hindsight memories are retrieved.

**Important:** Groq generates troubleshooting responses, while Hindsight handles memory retention and recall. These are separate responsibilities.

### 4. Confirmation-Based Ticket Creation

- AI recommends a support ticket based on the conversation.
- Employees can review the ticket title, category, priority, and description.
- A real ticket is created only after the employee explicitly confirms.
- Ticket information is saved in the SQLite database.
- Guardrails prevent the AI from claiming that a ticket was created before confirmation.

### 5. Administrator Console

- Separate admin login and role-based access control.
- View and manage all support tickets.
- Search and filter tickets by status, priority, and category.
- Assign tickets to support agents.
- Update ticket status and priority.
- Add public support notes or private internal notes.
- Access the employee directory and ticket information.

### 6. Analytics Dashboard

The Admin Console includes live analytics using Recharts:

- Total tickets.
- Open, in-progress, and resolved tickets.
- Critical tickets.
- Total registered employees.
- Seven-day ticket creation trend.
- Ticket status distribution.
- Ticket category breakdown.

### 7. Security and Privacy

- JWT-based authentication.
- Password hashing using bcrypt.
- Role-based access control.
- Employee-specific ticket and conversation access.
- Admin-only ticket management operations.
- Internal notes are hidden from employees.
- Separate Hindsight memory banks for individual employees.

## System Architecture

```text
              REACT + VITE FRONTEND
       Employee Portal | Admin Console
                       |
                 HTTP / REST API
                 Bearer JWT
                       |
                       v
                 FASTAPI BACKEND
          Authentication | RBAC
          Tickets | Chat | Analytics
                       |
          +------------+------------+
          |            |            |
          v            v            v
       SQLITE        GROQ API    HINDSIGHT
     SQLAlchemy       AI Chat    Retain & Recall
     Application      Responses  Employee Memory
       Data
```

## Project Structure

```text
WorkAssist/
|
|-- README.md
|-- .env.example
|
|-- backend/
|   |-- app/
|   |   |-- api/
|   |   |-- core/
|   |   |-- models/
|   |   |-- schemas/
|   |   |-- services/
|   |   |-- database.py
|   |   |-- init_db.py
|   |   |-- main.py
|   |
|   |-- tests/
|   |-- requirements.txt
|   |-- workassist.db
|
|-- frontend/
    |-- src/
    |   |-- components/
    |   |-- context/
    |   |-- layouts/
    |   |-- pages/
    |   |   |-- auth/
    |   |   |-- employee/
    |   |   |-- admin/
    |   |-- services/
    |   |-- utils/
    |   |-- App.jsx
    |   |-- main.jsx
    |
    |-- package.json
    |-- vite.config.js
```

## Installation and Setup

### Prerequisites

- Python 3.10 or later.
- Node.js 18 or later.
- npm.
- Groq API key.
- Hindsight service (optional, required for live persistent memory).

### 1. Configure Environment Variables

Copy `.env.example` to `.env` in the project root.

On Windows PowerShell:

```powershell
Copy-Item .env.example .env
```

Configure the required Groq API key and other environment variables.

### 2. Install Backend Dependencies

```powershell
cd backend
python -m venv venv
.\venv\Scripts\Activate.ps1
pip install -r requirements.txt
python -m app.init_db
```

### 3. Start the Backend

```powershell
python -m uvicorn app.main:app --reload --port 8000
```

Backend: `http://localhost:8000`

API Documentation: `http://localhost:8000/docs`

### 4. Install Frontend Dependencies

Open another terminal:

```powershell
cd frontend
npm install
```

### 5. Start the Frontend

```powershell
npm run dev -- --port 5173
```

Frontend: `http://localhost:5173`

## Environment Variables

| Variable | Purpose |
|---|---|
| APP_NAME | Application name |
| APP_ENV | Runtime environment |
| DATABASE_URL | SQLite database connection |
| JWT_SECRET_KEY | JWT signing secret |
| JWT_ALGORITHM | JWT algorithm |
| ACCESS_TOKEN_EXPIRE_MINUTES | Token expiry duration |
| GROQ_API_KEY | Groq API authentication |
| GROQ_MODEL | Primary AI model |
| HINDSIGHT_BASE_URL | Hindsight service URL |
| HINDSIGHT_API_KEY | Optional Hindsight Cloud key |
| HINDSIGHT_ENABLED | Enable or disable memory integration |
| HINDSIGHT_TIMEOUT_SECONDS | Hindsight request timeout |

Refer to `.env.example` for the complete configuration.

## Demo Accounts

The application includes seeded demonstration accounts.

| Role | Name | Email |
|---|---|---|
| Employee | Alex Rivera | alex.employee@workassist.com |
| Employee | Sarah Chen | sarah.employee@workassist.com |
| Admin | Priya Sharma | admin@workassist.com |
| Admin | Marcus Vance | support@workassist.com |

Demo passwords are available in the development seed configuration. Change or disable public demo credentials before using the application with real employee data.

## API Modules

| Module | Main Functionality |
|---|---|
| Authentication | Registration, login, JWT validation |
| Employees | Profiles, dashboard, employee directory |
| Tickets | Ticket creation, tracking, updates, assignment |
| Chat | AI troubleshooting and conversation management |
| Memory | Hindsight status, retain and recall |
| Analytics | Ticket statistics and charts |

## Testing

Backend tests:

```powershell
cd backend
python -m pytest -v
```

Frontend production build:

```powershell
cd frontend
npm run build
```

The backend test suite covers database operations, authentication, ticket management, employee isolation, admin permissions, AI chat, confirmation-based ticket creation, and Hindsight integration.

## Hindsight Setup and Limitations

Hindsight is an external service. It must be reachable for persistent memory to work.

**Option 1 – Local Service**

Run a Hindsight server and configure:

```env
HINDSIGHT_BASE_URL=http://localhost:8888
HINDSIGHT_ENABLED=true
```

**Option 2 – Hindsight Cloud**

Configure:

```env
HINDSIGHT_BASE_URL=https://api.hindsight.vectorize.io
HINDSIGHT_API_KEY=your_api_key
HINDSIGHT_ENABLED=true
```

If Hindsight is unavailable, WorkAssist continues to provide ordinary Groq-powered AI troubleshooting. It does not pretend that memories were recalled when the memory service is offline.

For a deployed environment, configure the Hindsight service URL and credentials for the backend environment. A local `localhost` address will not connect to a separately hosted production backend.

## Future Enhancements

- More IT troubleshooting categories.
- Improved memory retrieval and context handling.
- Email notifications for ticket updates.
- More advanced analytics and reporting.
- Integration with enterprise identity and support systems.
- Improved production deployment and monitoring.

## Conclusion

WorkAssist combines AI troubleshooting, persistent employee memory, and enterprise ticket management in one platform.

By using Groq for AI-powered responses and Hindsight for persistent memory, it aims to make IT support more continuous, organized, and employee-friendly.

**WorkAssist – Smarter IT Support Through AI and Persistent Memory.**
