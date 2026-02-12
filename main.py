"""
TruthLayer MVP - FastAPI Application
Main application entry point
"""

from fastapi import FastAPI, Request
from fastapi.middleware.cors import CORSMiddleware
from fastapi.responses import JSONResponse, FileResponse
from fastapi.staticfiles import StaticFiles
from slowapi import Limiter, _rate_limit_exceeded_handler
from slowapi.util import get_remote_address
from slowapi.errors import RateLimitExceeded
from loguru import logger
import sys
import os

from config import settings
from api.v1 import (
    certify_router,
    certificates_router,
    proofs_router,
    health_router,
    async_verify_router,
    audit_router,
    api_keys_router,
    webhooks_router,
    ingestion_router,
)
from api.middleware import APIKeyMiddleware

# Prometheus metrics (optional - graceful fallback if not installed)
try:
    from core.metrics import setup_prometheus_instrumentator, set_application_info

    PROMETHEUS_AVAILABLE = True
except ImportError:
    PROMETHEUS_AVAILABLE = False
    logger.warning("prometheus-fastapi-instrumentator not installed - metrics disabled")

# Configure logging
logger.remove()
logger.add(
    sys.stderr,
    level=settings.log_level,
    format="<green>{time:YYYY-MM-DD HH:mm:ss}</green> | <level>{level: <8}</level> | <cyan>{name}</cyan>:<cyan>{function}</cyan> - <level>{message}</level>",
)

# Initialize rate limiter
limiter = Limiter(key_func=get_remote_address)

from contextlib import asynccontextmanager


@asynccontextmanager
async def lifespan(app: FastAPI):
    """
    Lifespan context manager for startup and shutdown events.
    """
    # Startup
    logger.info("=" * 60)
    logger.info(f"Starting {settings.api_title} v{settings.api_version}")
    logger.info(f"Environment: {settings.log_level}")
    logger.info(f"Database: {settings.database_url.split('@')[-1]}")  # Hide credentials
    logger.info("=" * 60)

    # Initialize Redis cache
    from core.cache import get_cache

    cache = await get_cache()
    if cache.client:
        logger.info("Redis cache initialized")
    else:
        logger.warning("Running without Redis cache")

    yield

    # Shutdown
    logger.info("Shutting down TruthLayer API")
    if cache:
        await cache.close()
        logger.info("Redis cache disconnected")


# Create FastAPI app
app = FastAPI(
    title=settings.api_title,
    version=settings.api_version,
    description="""
    ## TruthLayer API - AI Verification/Certification Platform

    TruthLayer validates AI-generated claims against authoritative data sources (FDA),
    providing cryptographic proof of verification for legal/insurance purposes.

    ### Authentication
    Most endpoints require an API key. Click **Authorize** and enter: `tl-dev-key-2026`

    ### Key Features:
    - **Semantic Retrieval**: Vector + full-text hybrid search over FDA data
    - **Automated Validation**: Rule-based validation + confidence scoring
    - **Risk Assessment**: Insurance/regulatory risk level classification
    - **Smart Routing**: Auto-certify or route to human experts
    - **Cryptographic Proofs**: Tamper-evident certificates with SHA-256 hashing
    - **Audit Trail**: Immutable logs for compliance and reproducibility

    ### Workflow:
    1. Submit claim via POST /v1/certify
    2. System retrieves evidence from FDA database
    3. Validates claim against authoritative sources
    4. Calculates confidence score and risk level
    5. Auto-certifies OR routes to expert review
    6. Returns certificate with cryptographic proof

    ### Use Cases:
    - Healthcare AI output verification
    - Drug information validation
    - Medical documentation compliance
    - Insurance claim verification
    """,
    docs_url="/docs",
    redoc_url="/redoc",
    lifespan=lifespan,
    swagger_ui_parameters={
        "persistAuthorization": True,
    },
)

# Add security scheme for Swagger UI
from fastapi.openapi.utils import get_openapi

def custom_openapi():
    if app.openapi_schema:
        return app.openapi_schema
    openapi_schema = get_openapi(
        title=app.title,
        version=app.version,
        description=app.description,
        routes=app.routes,
    )
    openapi_schema["components"]["securitySchemes"] = {
        "APIKeyHeader": {
            "type": "apiKey",
            "in": "header",
            "name": "X-API-Key",
            "description": "Enter your API key (e.g., truthlayer_dev_key_2024)"
        }
    }
    # Apply security globally to all endpoints
    openapi_schema["security"] = [{"APIKeyHeader": []}]
    app.openapi_schema = openapi_schema
    return app.openapi_schema

app.openapi = custom_openapi

# Add rate limiter
app.state.limiter = limiter
app.add_exception_handler(RateLimitExceeded, _rate_limit_exceeded_handler)

# Add CORS middleware
app.add_middleware(
    CORSMiddleware,
    allow_origins=["*"],  # Configure appropriately for production
    allow_credentials=True,
    allow_methods=["*"],
    allow_headers=["*"],
)

# Add API Key middleware (enforced when require_api_key=True)
app.add_middleware(APIKeyMiddleware, require_api_key=settings.require_api_key)

# Include routers
app.include_router(health_router)
app.include_router(certify_router)
app.include_router(certificates_router)
app.include_router(proofs_router)
app.include_router(async_verify_router)
app.include_router(audit_router)
app.include_router(api_keys_router)
app.include_router(webhooks_router)
app.include_router(ingestion_router)

# Initialize Prometheus instrumentation (must be after app creation, before server start)
if PROMETHEUS_AVAILABLE:
    from prometheus_client import generate_latest, CONTENT_TYPE_LATEST
    from fastapi.responses import Response

    # Setup instrumentator for HTTP metrics
    instrumentator = setup_prometheus_instrumentator(app)
    instrumentator.instrument(app)
    set_application_info(version=settings.api_version, environment=settings.log_level)

    # Manual /metrics endpoint for reliability
    @app.get("/metrics", include_in_schema=True, tags=["Monitoring"])
    async def metrics():
        """Prometheus metrics endpoint"""
        return Response(content=generate_latest(), media_type=CONTENT_TYPE_LATEST)

    logger.info("Prometheus metrics initialized at /metrics")


@app.get("/")
async def root():
    """Root endpoint - API information"""
    return {
        "name": "TruthLayer API",
        "version": settings.api_version,
        "description": "AI Verification/Certification Platform",
        "documentation": "/docs",
        "demo": "/demo",
        "health": "/v1/health",
    }


@app.get("/demo")
async def demo():
    """Serve the demo UI"""
    demo_path = os.path.join(os.path.dirname(__file__), "demo.html")
    return FileResponse(demo_path, media_type="text/html")


@app.get("/admin")
async def admin():
    """Serve the admin dashboard UI"""
    admin_path = os.path.join(os.path.dirname(__file__), "admin.html")
    return FileResponse(admin_path, media_type="text/html")


# Global exception handler
@app.exception_handler(Exception)
async def global_exception_handler(request: Request, exc: Exception):
    """Global exception handler for unhandled errors"""
    logger.error(f"Unhandled exception: {str(exc)}")
    return JSONResponse(
        status_code=500,
        content={"detail": "Internal server error", "type": type(exc).__name__},
    )


if __name__ == "__main__":
    import uvicorn

    uvicorn.run(
        "main:app",
        host=settings.api_host,
        port=settings.api_port,
        reload=True,
        log_level=settings.log_level.lower(),
    )
