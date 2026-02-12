"""
API Endpoint: GET /v1/audit
Query audit logs for compliance and debugging
"""
from fastapi import APIRouter, Depends, Query, HTTPException
from sqlalchemy.ext.asyncio import AsyncSession
from sqlalchemy import select, func, desc
from pydantic import BaseModel, Field
from typing import Optional, List, Dict, Any
from datetime import datetime, timedelta
from loguru import logger

from db import get_db
from db.models import AuditLog, Certificate

router = APIRouter(prefix="/v1", tags=["audit"])


class AuditLogEntry(BaseModel):
    """Audit log entry response model."""
    id: int
    certificate_id: str
    action: str
    actor: str
    details: Optional[Dict[str, Any]] = None
    timestamp: datetime

    class Config:
        from_attributes = True


class AuditLogResponse(BaseModel):
    """Response model for audit log queries."""
    total: int
    page: int
    page_size: int
    logs: List[AuditLogEntry]


class AuditStatsResponse(BaseModel):
    """Response model for audit statistics."""
    total_logs: int
    total_certificates: int
    actions_breakdown: Dict[str, int]
    recent_activity: List[AuditLogEntry]


@router.get("/audit/logs", response_model=AuditLogResponse)
async def get_audit_logs(
    certificate_id: Optional[str] = Query(None, description="Filter by certificate ID"),
    action: Optional[str] = Query(None, description="Filter by action type (created, verified, reviewed)"),
    actor: Optional[str] = Query(None, description="Filter by actor (system, expert_id)"),
    start_date: Optional[datetime] = Query(None, description="Filter logs after this date"),
    end_date: Optional[datetime] = Query(None, description="Filter logs before this date"),
    page: int = Query(1, ge=1, description="Page number"),
    page_size: int = Query(50, ge=1, le=100, description="Results per page"),
    db: AsyncSession = Depends(get_db)
):
    """
    Query audit logs with filtering and pagination.

    Use this endpoint to:
    - Track all certification actions
    - Audit specific certificates
    - Debug verification issues
    - Generate compliance reports
    """
    try:
        # Build query with filters
        stmt = select(AuditLog)

        if certificate_id:
            stmt = stmt.filter(AuditLog.certificate_id == certificate_id)
        if action:
            stmt = stmt.filter(AuditLog.action == action)
        if actor:
            stmt = stmt.filter(AuditLog.actor == actor)
        if start_date:
            stmt = stmt.filter(AuditLog.timestamp >= start_date)
        if end_date:
            stmt = stmt.filter(AuditLog.timestamp <= end_date)

        # Count total matching records
        count_stmt = select(func.count()).select_from(stmt.subquery())
        total_result = await db.execute(count_stmt)
        total = total_result.scalar() or 0

        # Apply pagination and ordering
        offset = (page - 1) * page_size
        stmt = stmt.order_by(desc(AuditLog.timestamp)).offset(offset).limit(page_size)

        result = await db.execute(stmt)
        logs = result.scalars().all()

        return AuditLogResponse(
            total=total,
            page=page,
            page_size=page_size,
            logs=[AuditLogEntry.model_validate(log) for log in logs]
        )

    except Exception as e:
        logger.error(f"Failed to query audit logs: {e}")
        raise HTTPException(status_code=500, detail=f"Failed to query audit logs: {str(e)}")


@router.get("/audit/certificate/{certificate_id}", response_model=List[AuditLogEntry])
async def get_certificate_audit_trail(
    certificate_id: str,
    db: AsyncSession = Depends(get_db)
):
    """
    Get complete audit trail for a specific certificate.

    Returns all actions performed on the certificate in chronological order.
    """
    try:
        stmt = select(AuditLog).filter(
            AuditLog.certificate_id == certificate_id
        ).order_by(AuditLog.timestamp)

        result = await db.execute(stmt)
        logs = result.scalars().all()

        if not logs:
            # Check if certificate exists
            cert_stmt = select(Certificate).filter(Certificate.id == certificate_id)
            cert_result = await db.execute(cert_stmt)
            if not cert_result.scalar_one_or_none():
                raise HTTPException(status_code=404, detail="Certificate not found")

        return [AuditLogEntry.model_validate(log) for log in logs]

    except HTTPException:
        raise
    except Exception as e:
        logger.error(f"Failed to get certificate audit trail: {e}")
        raise HTTPException(status_code=500, detail=str(e))


@router.get("/audit/stats", response_model=AuditStatsResponse)
async def get_audit_stats(
    days: int = Query(7, ge=1, le=90, description="Number of days to analyze"),
    db: AsyncSession = Depends(get_db)
):
    """
    Get audit statistics for monitoring and compliance.

    Returns:
    - Total logs and certificates
    - Breakdown by action type
    - Recent activity
    """
    try:
        cutoff = datetime.utcnow() - timedelta(days=days)

        # Total logs
        total_logs_result = await db.execute(select(func.count(AuditLog.id)))
        total_logs = total_logs_result.scalar() or 0

        # Total certificates
        total_certs_result = await db.execute(select(func.count(Certificate.id)))
        total_certs = total_certs_result.scalar() or 0

        # Actions breakdown (last N days)
        actions_stmt = select(
            AuditLog.action,
            func.count(AuditLog.id)
        ).filter(
            AuditLog.timestamp >= cutoff
        ).group_by(AuditLog.action)

        actions_result = await db.execute(actions_stmt)
        actions_breakdown = {action: count for action, count in actions_result.all()}

        # Recent activity
        recent_stmt = select(AuditLog).order_by(
            desc(AuditLog.timestamp)
        ).limit(10)

        recent_result = await db.execute(recent_stmt)
        recent_logs = recent_result.scalars().all()

        return AuditStatsResponse(
            total_logs=total_logs,
            total_certificates=total_certs,
            actions_breakdown=actions_breakdown,
            recent_activity=[AuditLogEntry.model_validate(log) for log in recent_logs]
        )

    except Exception as e:
        logger.error(f"Failed to get audit stats: {e}")
        raise HTTPException(status_code=500, detail=str(e))
