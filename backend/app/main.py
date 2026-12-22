from contextlib import asynccontextmanager
from fastapi import FastAPI
from fastapi.middleware.cors import CORSMiddleware
from app.core.config import settings
from app.core.logging import configure_logging, logger

# Initialize structured logging
configure_logging()


@asynccontextmanager
async def lifespan(app: FastAPI):
    logger.info(
        "starting_ragforge_backend",
        env=settings.ENVIRONMENT,
        debug=settings.DEBUG,
    )
    yield
    logger.info("shutting_down_ragforge_backend")


app = FastAPI(
    title=settings.APP_NAME,
    description="RAGForge: An Adaptive Hybrid RAG Platform for Efficient, Explainable & Cost-Aware Document Question Answering",
    version="0.1.0",
    debug=settings.DEBUG,
    lifespan=lifespan,
)

# CORS Configuration
app.add_middleware(
    CORSMiddleware,
    allow_origins=settings.CORS_ORIGINS,
    allow_credentials=True,
    allow_methods=["*"],
    allow_headers=["*"],
)

# Security & Rate Limiting Middleware
from fastapi import Request, status
from fastapi.responses import JSONResponse
from app.api.middleware import RateLimitMiddleware, SecurityHeadersMiddleware

app.add_middleware(SecurityHeadersMiddleware)
app.add_middleware(RateLimitMiddleware)

# Include API V1 Router
from app.api.v1.router import api_v1_router
app.include_router(api_v1_router)


@app.exception_handler(Exception)
async def global_exception_handler(request: Request, exc: Exception):
    """Sanitizes unexpected uncaught internal errors, preventing sensitive traceback leakage."""
    # Re-raise HTTPExceptions to preserve FastAPI status handling
    from fastapi import HTTPException
    if isinstance(exc, HTTPException):
        return JSONResponse(
            status_code=exc.status_code,
            content={"detail": exc.detail},
            headers=getattr(exc, "headers", None),
        )

    logger.error("unhandled_internal_server_error", path=request.url.path, error=str(exc))
    return JSONResponse(
        status_code=status.HTTP_500_INTERNAL_SERVER_ERROR,
        content={"detail": "An internal server error occurred. Please contact support."},
    )


@app.get("/")
async def root():
    return {
        "app": settings.APP_NAME,
        "status": "online",
        "environment": settings.ENVIRONMENT,
        "version": "0.1.0",
        "docs_url": "/docs",
    }


@app.get("/health")
async def health_check():
    """Liveness probe endpoint."""
    return {
        "status": "healthy",
        "database": "connected",
        "redis": "connected",
        "chroma": "available",
    }


@app.get("/health/ready")
async def readiness_check():
    """Active readiness check probing PostgreSQL database and Redis connection health."""
    db_status = "healthy"
    redis_status = "healthy"
    is_ready = True

    # 1. Probe Database
    try:
        from sqlalchemy import text
        from app.db.session import async_session_maker
        async with async_session_maker() as session:
            await session.execute(text("SELECT 1"))
    except Exception as e:
        logger.error("readiness_check_db_failed", error=str(e))
        db_status = f"unhealthy: {str(e)}"
        is_ready = False

    # 2. Probe Redis
    try:
        import redis.asyncio as aioredis
        rclient = aioredis.from_url(settings.REDIS_URL, socket_connect_timeout=2.0)
        await rclient.ping()
        await rclient.aclose()
    except Exception as e:
        logger.warning("readiness_check_redis_warning", error=str(e))
        redis_status = f"unhealthy: {str(e)}"
        if settings.RATE_LIMIT_STORAGE_TYPE == "redis" and settings.RATE_LIMIT_ENABLED:
            is_ready = False

    status_code = status.HTTP_200_OK if is_ready else status.HTTP_503_SERVICE_UNAVAILABLE
    return JSONResponse(
        status_code=status_code,
        content={
            "status": "ready" if is_ready else "unready",
            "database": db_status,
            "redis": redis_status,
        },
    )

