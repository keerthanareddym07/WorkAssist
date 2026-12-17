"""FastAPI entry point for WorkAssist backend."""

from contextlib import asynccontextmanager

from fastapi import FastAPI
from fastapi.middleware.cors import CORSMiddleware

from app.api import analytics, auth, chat, employees, tickets
from app.core.config import settings
from app.init_db import init_db
from app.services.groq_service import is_groq_configured, resolve_groq_model


@asynccontextmanager
async def lifespan(_app: FastAPI):
    """Initialize SQLite tables and demo records on application startup."""
    init_db()
    yield


app = FastAPI(
    title=settings.APP_NAME,
    description="AI-Powered Enterprise Helpdesk System with Groq and Hindsight Persistent Memory",
    version="1.0.0",
    lifespan=lifespan,
)

app.add_middleware(
    CORSMiddleware,
    allow_origins=[
        settings.FRONTEND_URL,
        "http://localhost:5173",
        "http://127.0.0.1:5173",
        "http://localhost:4173",
        "http://127.0.0.1:4173",
    ],
    allow_credentials=True,
    allow_methods=["*"],
    allow_headers=["*"],
)

app.include_router(auth.router)
app.include_router(employees.router)
app.include_router(tickets.router)
app.include_router(analytics.router)
app.include_router(chat.router)


@app.get("/", tags=["Health"])
def root():
    """Basic root endpoint confirming API availability."""
    return {
        "service": settings.APP_NAME,
        "status": "running",
        "version": "1.0.0",
        "phase": "Integrated Full-Stack Application",
    }


@app.get("/health", tags=["Health"])
@app.get("/api/health", tags=["Health"])
def health_check():
    """Health check endpoint used by frontend and monitoring."""
    return {
        "status": "healthy",
        "app": settings.APP_NAME,
        "environment": settings.APP_ENV,
        "groq_configured": is_groq_configured(),
        "groq_model": resolve_groq_model(),
        "hindsight_base_url": settings.HINDSIGHT_BASE_URL,
    }
