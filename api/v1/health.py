"""
API Endpoint: GET /v1/health
Health check endpoint
"""
from fastapi import APIRouter, Depends
from sqlalchemy.ext.asyncio import AsyncSession
from sqlalchemy import text
from datetime import datetime
from loguru import logger

from api.schemas import HealthCheckResponse
from db import get_db
from config import settings

router = APIRouter(prefix="/v1", tags=["health"])


@router.get("/health", response_model=HealthCheckResponse)
async def health_check(db: AsyncSession = Depends(get_db)):
    """
    Health check endpoint to verify service status.
    
    Checks:
    - API is running
    - Database connection is alive
    - Returns API version
    """
    try:
        # Test database connection
        await db.execute(text("SELECT 1"))
        db_status = "connected"
    except Exception as e:
        logger.error(f"Database health check failed: {str(e)}")
        db_status = "disconnected"
    
    return HealthCheckResponse(
        status="healthy" if db_status == "connected" else "degraded",
        version=settings.api_version,
        database=db_status,
        timestamp=datetime.utcnow()
    )
