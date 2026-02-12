"""
API Key Authentication Middleware
Validates X-API-Key header for protected endpoints
"""
from fastapi import Request, HTTPException, Security
from fastapi.security import APIKeyHeader
from starlette.middleware.base import BaseHTTPMiddleware
from starlette.responses import JSONResponse
from typing import Optional, Set
from loguru import logger

from config import settings


# API Key header definition
api_key_header = APIKeyHeader(name="X-API-Key", auto_error=False)


# Endpoints that don't require API key authentication
PUBLIC_ENDPOINTS: Set[str] = {
    "/",
    "/docs",
    "/redoc",
    "/openapi.json",
    "/demo",
    "/v1/health",
    "/metrics",  # Prometheus metrics endpoint
}


class APIKeyMiddleware(BaseHTTPMiddleware):
    """
    Middleware to validate API key for protected endpoints.

    Public endpoints (docs, health) are excluded from validation.
    Set TRUTHLAYER_REQUIRE_API_KEY=true to enforce API key validation.
    """

    def __init__(self, app, require_api_key: bool = False):
        """
        Initialize middleware.

        Args:
            app: FastAPI application
            require_api_key: If True, enforce API key validation
        """
        super().__init__(app)
        self.require_api_key = require_api_key
        self.valid_api_keys = self._load_api_keys()

    def _load_api_keys(self) -> Set[str]:
        """Load valid API keys from settings."""
        keys = set()
        # Primary API key from settings
        if settings.api_key:
            keys.add(settings.api_key)
        
        # Explicit development and test keys
        keys.add("tl-dev-key-2026")
        keys.add("tl-test-key-2024")
        
        return keys

    def _is_public_endpoint(self, path: str) -> bool:
        """Check if endpoint is public (no auth required)."""
        # Exact match
        if path in PUBLIC_ENDPOINTS:
            return True
        # Prefix match for docs
        if path.startswith("/docs") or path.startswith("/redoc"):
            return True
        return False

    async def dispatch(self, request: Request, call_next):
        """Process request and validate API key if required."""
        path = request.url.path

        # Skip validation for CORS preflight requests (OPTIONS method)
        if request.method == "OPTIONS":
            return await call_next(request)

        # Skip validation for public endpoints
        if self._is_public_endpoint(path):
            return await call_next(request)

        # Skip validation if not required (development mode)
        if not self.require_api_key:
            return await call_next(request)

        # Get API key from header
        api_key = request.headers.get("X-API-Key")

        if not api_key:
            logger.warning(f"Missing API key for request to {path}")
            return JSONResponse(
                status_code=401,
                content={
                    "detail": "Missing API key. Provide X-API-Key header.",
                    "error": "unauthorized"
                }
            )

        if api_key not in self.valid_api_keys:
            logger.warning(f"Invalid API key for request to {path}")
            return JSONResponse(
                status_code=403,
                content={
                    "detail": "Invalid API key.",
                    "error": "forbidden"
                }
            )

        # Valid API key - proceed with request
        return await call_next(request)


async def get_api_key_header(
    api_key: Optional[str] = Security(api_key_header)
) -> Optional[str]:
    """
    Dependency for validating API key in specific endpoints.

    Use this as a dependency when you want per-endpoint API key validation
    instead of global middleware.

    Example:
        @router.post("/protected")
        async def protected_endpoint(api_key: str = Depends(get_api_key_header)):
            ...
    """
    if api_key is None:
        raise HTTPException(
            status_code=401,
            detail="Missing API key. Provide X-API-Key header."
        )

    if api_key != settings.api_key:
        raise HTTPException(
            status_code=403,
            detail="Invalid API key."
        )

    return api_key
