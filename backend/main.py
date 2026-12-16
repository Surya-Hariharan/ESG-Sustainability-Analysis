"""FastAPI entry point for the ESG analytics application."""

from contextlib import asynccontextmanager
import logging

from fastapi import FastAPI, Request
from fastapi.middleware.cors import CORSMiddleware
from fastapi.middleware.trustedhost import TrustedHostMiddleware
from fastapi.responses import JSONResponse
from psycopg2 import OperationalError
from psycopg2.errors import UndefinedTable
from psycopg2.pool import PoolError

from .api import assistant, company_analytics, risk_predictions, utility_peers
from .security import RequestSizeLimitMiddleware, SecurityHeadersMiddleware, configure_rate_limits, limiter
from .services.cache import cache_service
from .services.database import db_service
from .settings import settings

logging.basicConfig(level=settings.LOG_LEVEL)
logger = logging.getLogger(__name__)


@asynccontextmanager
async def lifespan(app: FastAPI):
    cache_service.connect()
    try:
        yield
    finally:
        db_service.close_pool()
        cache_service.close()


production = settings.ENVIRONMENT == "production"
app = FastAPI(
    title=settings.APP_NAME,
    version=settings.VERSION,
    lifespan=lifespan,
    docs_url=None if production else "/api/docs",
    redoc_url=None if production else "/api/redoc",
    openapi_url=None if production else "/openapi.json",
)

configure_rate_limits(app)
app.add_middleware(RequestSizeLimitMiddleware, max_bytes=256 * 1024)
if production:
    app.add_middleware(TrustedHostMiddleware, allowed_hosts=settings.ALLOWED_HOSTS)
app.add_middleware(SecurityHeadersMiddleware)
app.add_middleware(
    CORSMiddleware,
    allow_origins=settings.CORS_ORIGINS,
    allow_methods=["GET", "POST"],
    allow_headers=["Content-Type"],
)

app.include_router(company_analytics.router)
app.include_router(utility_peers.router)
app.include_router(risk_predictions.router)
app.include_router(assistant.router)


@app.exception_handler(OperationalError)
@app.exception_handler(UndefinedTable)
@app.exception_handler(PoolError)
async def database_unavailable(request: Request, exc: Exception):
    logger.warning("Database unavailable while serving %s", request.url.path)
    return JSONResponse({"detail": "Company data is temporarily unavailable."}, status_code=503)


@app.get("/health", tags=["System"])
@limiter.limit("20/minute")
def health_check(request: Request):
    database = db_service.get_health_status()
    return {
        "status": "healthy" if database["status"] == "healthy" else "degraded",
        "version": settings.VERSION,
        "environment": settings.ENVIRONMENT,
        "database": database,
        "cache": {"status": "available" if cache_service.is_available() else "unavailable"},
    }


@app.get("/", tags=["System"])
def root():
    return {
        "message": f"Welcome to {settings.APP_NAME}",
        "version": settings.VERSION,
        "docs_url": app.docs_url,
        "health_url": "/health",
        "analytics_prefix": "/api/analytics",
        "predictions_prefix": "/api/predict",
    }
