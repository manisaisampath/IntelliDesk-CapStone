"""FastAPI application entry point for IntelliDesk."""

import logging
from time import perf_counter

from fastapi import FastAPI
from fastapi.middleware.cors import CORSMiddleware
from fastapi.responses import JSONResponse
from sqlalchemy import text
from starlette.requests import Request
from starlette.types import ASGIApp

from .api.agent import router as agent_router
from .api.ai import knowledge_ai_router, knowledge_router
from .api.ai import router as ai_router
from .api.approvals import router as approvals_router
from .api.auth import router as auth_router
from .api.tickets import router as tickets_router
from .api.users import router as users_router
from .core.config import settings
from .core.database import engine

logger = logging.getLogger("intellidesk_api")


def create_app() -> FastAPI:
    """Create the IntelliDesk API application."""
    application = FastAPI(
        title="IntelliDesk API",
        description="Backend API for the IntelliDesk support ticket platform.",
        version="0.1.0",
    )
    application.include_router(auth_router, prefix="/api/v1")
    application.include_router(users_router, prefix="/api/v1")
    application.include_router(tickets_router, prefix="/api/v1")
    application.include_router(approvals_router, prefix="/api/v1")
    application.include_router(agent_router, prefix="/api/v1")
    application.include_router(ai_router, prefix="/api/v1")
    application.include_router(knowledge_router, prefix="/api/v1")
    application.include_router(knowledge_ai_router, prefix="/api/v1")

    @application.middleware("http")
    async def record_request_metrics(request: Request, call_next):
        started = perf_counter()
        response = await call_next(request)
        logger.info(
            "api_request",
            extra={
                "method": request.method,
                "path": request.url.path,
                "status_code": response.status_code,
                "duration_ms": round((perf_counter() - started) * 1000, 2),
            },
        )
        return response

    @application.get("/health", tags=["system"])
    async def health() -> dict[str, str]:
        """Return the service health status."""
        return {"status": "healthy"}

    @application.get("/health/ready", tags=["system"])
    async def ready():
        """Report local readiness without exposing credentials or private data."""
        database_ready = False
        try:
            async with engine.connect() as connection:
                await connection.execute(text("SELECT 1"))
            database_ready = True
        except Exception:
            database_ready = False

        chroma_ready = True
        try:
            from pathlib import Path

            Path(settings.chroma_persist_directory).mkdir(parents=True, exist_ok=True)
        except Exception:
            chroma_ready = False

        payload = {
            "status": "ready" if database_ready and chroma_ready else "degraded",
            "database": "ready" if database_ready else "unavailable",
            "chroma": "ready" if chroma_ready else "unavailable",
        }
        if database_ready and chroma_ready:
            return payload
        return JSONResponse(status_code=503, content=payload)

    return application


def with_cors(application: ASGIApp) -> CORSMiddleware:
    """Wrap the full ASGI application so even unhandled errors get CORS headers."""
    origins = [origin.strip() for origin in settings.cors_origins.split(",") if origin.strip()]
    if not origins:
        origins = ["http://localhost:5173", "http://127.0.0.1:5173"]
    return CORSMiddleware(
        app=application,
        allow_origins=origins,
        allow_credentials=True,
        allow_methods=["GET", "POST", "PATCH", "OPTIONS"],
        allow_headers=[
            "Accept",
            "Authorization",
            "Content-Type",
            "Origin",
            "X-Requested-With",
        ],
        max_age=600,
    )


app = with_cors(create_app())
