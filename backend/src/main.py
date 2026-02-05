"""
AxoBot Backend - Main FastAPI Application
"""

from contextlib import asynccontextmanager
from typing import AsyncGenerator

from fastapi import FastAPI
from fastapi.middleware.cors import CORSMiddleware
from fastapi.responses import JSONResponse
import structlog

from src.core.config import settings
from src.core.database import init_db, close_db
from src.core.redis import init_redis, close_redis
from src.api import auth, chat, knowledge, tools, analytics, health, dashboard


# Configure structured logging
structlog.configure(
    processors=[
        structlog.stdlib.filter_by_level,
        structlog.stdlib.add_logger_name,
        structlog.stdlib.add_log_level,
        structlog.processors.TimeStamper(fmt="iso"),
        structlog.processors.JSONRenderer()
    ],
    wrapper_class=structlog.stdlib.BoundLogger,
    context_class=dict,
    logger_factory=structlog.stdlib.LoggerFactory(),
)

logger = structlog.get_logger()


@asynccontextmanager
async def lifespan(app: FastAPI) -> AsyncGenerator[None, None]:
    """Application lifespan - startup and shutdown events."""
    # Startup
    logger.info("Starting AxoBot API", version=settings.VERSION)

    await init_db()
    await init_redis()

    logger.info("All services initialized successfully")

    yield

    # Shutdown
    logger.info("Shutting down AxoBot API")
    await close_db()
    await close_redis()
    logger.info("Shutdown complete")


# Create FastAPI application
app = FastAPI(
    title="AxoBot API",
    description="Production-grade embeddable AI assistant platform API",
    version=settings.VERSION,
    docs_url="/docs" if settings.DEBUG else None,
    redoc_url="/redoc" if settings.DEBUG else None,
    lifespan=lifespan,
)

# CORS configuration
app.add_middleware(
    CORSMiddleware,
    allow_origins=settings.CORS_ORIGINS,
    allow_credentials=True,
    allow_methods=["*"],
    allow_headers=["*"],
)


# Exception handlers
@app.exception_handler(Exception)
async def global_exception_handler(request, exc):
    """Global exception handler for unhandled errors."""
    logger.error(
        "Unhandled exception",
        path=request.url.path,
        method=request.method,
        error=str(exc),
    )
    return JSONResponse(
        status_code=500,
        content={"detail": "An unexpected error occurred"},
    )


# Include routers
app.include_router(health.router, tags=["Health"])
app.include_router(auth.router, prefix="/v1/auth", tags=["Authentication"])
app.include_router(chat.router, prefix="/v1/chat", tags=["Chat"])
app.include_router(knowledge.router, prefix="/v1/knowledge", tags=["Knowledge Base"])
app.include_router(tools.router, prefix="/v1/tools", tags=["Tools & Actions"])
app.include_router(analytics.router, prefix="/v1/analytics", tags=["Analytics"])
app.include_router(dashboard.router, prefix="/v1/dashboard", tags=["Dashboard"])


@app.get("/")
async def root():
    """Root endpoint - API information."""
    return {
        "name": "AxoBot API",
        "version": settings.VERSION,
        "status": "operational",
        "docs": "/docs" if settings.DEBUG else "disabled",
    }
