"""
RAG Starter Kit - FastAPI Application Entry Point
"""

import logging
from contextlib import asynccontextmanager

from fastapi import FastAPI, Request
from fastapi.middleware.cors import CORSMiddleware
from fastapi.responses import JSONResponse
from slowapi import Limiter, _rate_limit_exceeded_handler
from slowapi.errors import RateLimitExceeded
from slowapi.util import get_remote_address

from app.config import settings, setup_logging

setup_logging()
logger = logging.getLogger(__name__)

limiter = Limiter(key_func=get_remote_address, default_limits=[f"{settings.rate_limit_per_minute}/minute"])


@asynccontextmanager
async def lifespan(app: FastAPI):
    """Application lifespan handler for startup/shutdown events."""
    logger.info("Starting %s v%s", settings.app_name, settings.app_version)
    logger.info("Environment: %s", settings.environment)

    from app.db.vector_db import init_pinecone
    from app.db.supabase import init_supabase
    from app.services.scheduler import init_scheduler

    await init_supabase()
    await init_pinecone()
    await init_scheduler()

    yield

    from app.services.scheduler import shutdown_scheduler
    await shutdown_scheduler()
    logger.info("Application shutdown complete")


def create_app() -> FastAPI:
    """Create and configure the FastAPI application."""
    app = FastAPI(
        title=settings.app_name,
        version=settings.app_version,
        description="Domain-agnostic RAG system with document processing, vector search, and LLM-powered Q&A",
        lifespan=lifespan,
        docs_url=f"{settings.api_prefix}/docs" if settings.debug else None,
        redoc_url=f"{settings.api_prefix}/redoc" if settings.debug else None,
    )

    # Rate limiting
    app.state.limiter = limiter
    app.add_exception_handler(RateLimitExceeded, _rate_limit_exceeded_handler)

    # CORS middleware
    app.add_middleware(
        CORSMiddleware,
        allow_origins=settings.cors_origins,
        allow_credentials=True,
        allow_methods=["*"],
        allow_headers=["*"],
    )

    # Import and register routers under versioned prefix
    from app.api.routes import auth, chat, documents, library, routines, prompts, admin, query, cases

    app.include_router(auth.router, prefix=f"{settings.api_prefix}/auth", tags=["Authentication"])
    app.include_router(chat.router, prefix=f"{settings.api_prefix}/chat", tags=["Chat"])
    app.include_router(documents.router, prefix=f"{settings.api_prefix}/documents", tags=["Documents"])
    app.include_router(library.router, prefix=f"{settings.api_prefix}/library", tags=["Library"])
    app.include_router(routines.router, prefix=f"{settings.api_prefix}/routines", tags=["Routines"])
    app.include_router(prompts.router, prefix=f"{settings.api_prefix}/prompts", tags=["Saved Prompts"])
    app.include_router(admin.router, prefix=f"{settings.api_prefix}/admin", tags=["Admin"])
    app.include_router(query.router, prefix=f"{settings.api_prefix}/query", tags=["Query"])
    app.include_router(cases.router, prefix=f"{settings.api_prefix}/cases", tags=["Cases"])

    @app.get("/health")
    async def health_check():
        """Basic health check endpoint."""
        return {"status": "healthy", "version": settings.app_version}

    @app.get("/health/ready")
    async def readiness_check():
        """Readiness check — verifies external dependencies are connected."""
        checks: dict = {}
        healthy = True

        # Supabase
        try:
            from app.db.supabase import get_supabase
            get_supabase()
            checks["supabase"] = "connected"
        except Exception:
            checks["supabase"] = "disconnected"
            healthy = False

        # Pinecone
        try:
            from app.db.vector_db import get_pinecone
            get_pinecone()
            checks["pinecone"] = "connected"
        except Exception:
            checks["pinecone"] = "disconnected"
            healthy = False

        # Claude API
        checks["anthropic_api_key"] = "configured" if settings.anthropic_api_key else "missing"
        if not settings.anthropic_api_key:
            healthy = False

        status_code = 200 if healthy else 503
        return JSONResponse(
            status_code=status_code,
            content={
                "status": "ready" if healthy else "degraded",
                "version": settings.app_version,
                "checks": checks,
            }
        )

    return app


app = create_app()


if __name__ == "__main__":
    import uvicorn
    uvicorn.run("app.main:app", host="0.0.0.0", port=8000, reload=settings.debug)
