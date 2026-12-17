"""FastAPI entry point for WorkAssist backend."""

from fastapi import FastAPI
from fastapi.middleware.cors import CORSMiddleware

from app.core.config import settings

app = FastAPI(
    title=settings.APP_NAME,
    description="AI-Powered Enterprise Helpdesk System with Groq and Hindsight Persistent Memory",
    version="0.2.0",
)

app.add_middleware(
    CORSMiddleware,
    allow_origins=[
        settings.FRONTEND_URL,
        "http://localhost:5173",
        "http://127.0.0.1:5173",
    ],
    allow_credentials=True,
    allow_methods=["*"],
    allow_headers=["*"],
)


@app.get("/", tags=["Health"])
def root():
    """Basic root endpoint confirming API availability."""
    return {
        "service": settings.APP_NAME,
        "status": "running",
        "phase": "Phase 2 - Project Setup & Skeleton",
    }


@app.get("/health", tags=["Health"])
@app.get("/api/health", tags=["Health"])
def health_check():
    """Health check endpoint used by frontend and monitoring."""
    return {
        "status": "healthy",
        "app": settings.APP_NAME,
        "environment": settings.APP_ENV,
        "groq_configured": bool(settings.GROQ_API_KEY and settings.GROQ_API_KEY != "your_groq_api_key_here"),
        "hindsight_base_url": settings.HINDSIGHT_BASE_URL,
    }
