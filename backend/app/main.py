"""
Legal RAG System - FastAPI Application Entry Point
"""

from contextlib import asynccontextmanager

from fastapi import FastAPI
from fastapi.middleware.cors import CORSMiddleware

from app.config import settings


@asynccontextmanager
async def lifespan(app: FastAPI):
    """Application lifespan handler for startup/shutdown events."""
    # Startup
    print(f"Starting {settings.app_name} v{settings.app_version}")
    print(f"Environment: {settings.environment}")

    # Initialize services
    from app.db.vector_db import init_pinecone
    from app.db.supabase import init_supabase
    from app.services.scheduler import init_scheduler

    await init_supabase()
    await init_pinecone()
    await init_scheduler()

    yield

    # Shutdown
    from app.services.scheduler import shutdown_scheduler
    await shutdown_scheduler()
    print("Application shutdown complete")


def create_app() -> FastAPI:
    """Create and configure the FastAPI application."""
    app = FastAPI(
        title=settings.app_name,
        version=settings.app_version,
        description="LOIS-style Legal Document Assistant with RAG capabilities",
        lifespan=lifespan,
        docs_url="/api/docs" if settings.debug else None,
        redoc_url="/api/redoc" if settings.debug else None,
    )

    # CORS middleware
    app.add_middleware(
        CORSMiddleware,
        allow_origins=settings.cors_origins,
        allow_credentials=True,
        allow_methods=["*"],
        allow_headers=["*"],
    )

    # Import and register routers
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
        """Health check endpoint."""
        return {"status": "healthy", "version": settings.app_version}

    return app


app = create_app()


if __name__ == "__main__":
    import uvicorn
    uvicorn.run("app.main:app", host="0.0.0.0", port=8000, reload=settings.debug)
