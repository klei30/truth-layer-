"""
API Endpoint: /v1/ingest
Ingestion management endpoints for FDA data pipeline
"""
from fastapi import APIRouter, Depends, BackgroundTasks, HTTPException
from sqlalchemy.ext.asyncio import AsyncSession
from sqlalchemy import text, func, select
from pydantic import BaseModel, Field
from typing import Optional, List, Dict, Any
from datetime import datetime
from loguru import logger
import subprocess
import sys
from pathlib import Path

from db import get_db

router = APIRouter(prefix="/v1/ingest", tags=["ingestion"])


# --- Schemas ---
class IngestionStats(BaseModel):
    """Database ingestion statistics"""
    total_facts: int
    facts_by_source: Dict[str, int]
    latest_ingestion: Optional[datetime]
    facts_last_7_days: int
    facts_last_24h: int


class IngestionTriggerRequest(BaseModel):
    """Request to trigger manual ingestion"""
    mode: str = Field(default="daily", description="Ingestion mode: daily, full, or test")
    limit: int = Field(default=100, ge=1, le=1000, description="Number of records to ingest")
    dry_run: bool = Field(default=False, description="Show what would happen without executing")


class IngestionTriggerResponse(BaseModel):
    """Response from ingestion trigger"""
    status: str
    message: str
    mode: str
    limit: int
    started_at: datetime
    task_id: Optional[str] = None


class AirbyteWebhookPayload(BaseModel):
    """Airbyte sync notification payload"""
    connection_id: Optional[str] = None
    workspace_id: Optional[str] = None
    job_id: Optional[str] = None
    status: str = Field(..., description="Airbyte job status: succeeded, failed, cancelled")
    records_synced: Optional[int] = None
    bytes_synced: Optional[int] = None
    started_at: Optional[datetime] = None
    ended_at: Optional[datetime] = None


# --- Background task for ingestion ---
def run_ingestion_task(mode: str, limit: int):
    """Background task to run ingestion script"""
    project_root = Path(__file__).parent.parent.parent
    script_path = project_root / "scripts" / "scheduler.py"

    if not script_path.exists():
        logger.error(f"Scheduler script not found at {script_path}")
        return

    cmd = [sys.executable, str(script_path), "--mode", mode, "--limit", str(limit)]

    try:
        logger.info(f"Starting ingestion task: mode={mode}, limit={limit}")
        result = subprocess.run(cmd, capture_output=True, text=True, timeout=600)

        if result.returncode == 0:
            logger.info(f"Ingestion completed successfully: {result.stdout[-500:]}")
        else:
            logger.error(f"Ingestion failed: {result.stderr[-500:]}")
    except Exception as e:
        logger.error(f"Ingestion task error: {str(e)}")


# --- Endpoints ---
@router.get("/stats", response_model=IngestionStats)
async def get_ingestion_stats(db: AsyncSession = Depends(get_db)):
    """
    Get database ingestion statistics.

    Returns counts by source, latest ingestion time, and recent activity.
    """
    try:
        # Total facts
        total_result = await db.execute(text("SELECT COUNT(*) FROM facts"))
        total_facts = total_result.scalar() or 0

        # Facts by source
        source_result = await db.execute(text("""
            SELECT COALESCE(ingestion_source, 'unknown') as source, COUNT(*) as count
            FROM facts
            GROUP BY ingestion_source
        """))
        facts_by_source = {row[0]: row[1] for row in source_result.fetchall()}

        # Latest ingestion
        latest_result = await db.execute(text("""
            SELECT MAX(ingested_at) FROM facts WHERE ingested_at IS NOT NULL
        """))
        latest_ingestion = latest_result.scalar()

        # Facts in last 7 days
        week_result = await db.execute(text("""
            SELECT COUNT(*) FROM facts
            WHERE ingested_at > NOW() - INTERVAL '7 days'
        """))
        facts_last_7_days = week_result.scalar() or 0

        # Facts in last 24 hours
        day_result = await db.execute(text("""
            SELECT COUNT(*) FROM facts
            WHERE ingested_at > NOW() - INTERVAL '24 hours'
        """))
        facts_last_24h = day_result.scalar() or 0

        return IngestionStats(
            total_facts=total_facts,
            facts_by_source=facts_by_source,
            latest_ingestion=latest_ingestion,
            facts_last_7_days=facts_last_7_days,
            facts_last_24h=facts_last_24h
        )
    except Exception as e:
        logger.error(f"Error getting ingestion stats: {str(e)}")
        raise HTTPException(status_code=500, detail=f"Database error: {str(e)}")


@router.post("/trigger", response_model=IngestionTriggerResponse)
async def trigger_ingestion(
    request: IngestionTriggerRequest,
    background_tasks: BackgroundTasks
):
    """
    Trigger manual data ingestion.

    Modes:
    - daily: Ingest sample FDA data (default)
    - full: Full targeted drug ingestion
    - test: Test OpenFDA API connection only
    """
    if request.mode not in ["daily", "full", "test"]:
        raise HTTPException(status_code=400, detail="Invalid mode. Use: daily, full, or test")

    if request.dry_run:
        return IngestionTriggerResponse(
            status="dry_run",
            message=f"Would run {request.mode} ingestion with limit={request.limit}",
            mode=request.mode,
            limit=request.limit,
            started_at=datetime.utcnow()
        )

    # Start background task
    background_tasks.add_task(run_ingestion_task, request.mode, request.limit)

    logger.info(f"Ingestion triggered: mode={request.mode}, limit={request.limit}")

    return IngestionTriggerResponse(
        status="started",
        message=f"Ingestion task started in background",
        mode=request.mode,
        limit=request.limit,
        started_at=datetime.utcnow(),
        task_id=f"ingest-{datetime.utcnow().strftime('%Y%m%d%H%M%S')}"
    )


@router.post("/airbyte/webhook")
async def airbyte_webhook(
    payload: AirbyteWebhookPayload,
    db: AsyncSession = Depends(get_db)
):
    """
    Webhook endpoint for Airbyte sync notifications.

    Called by Airbyte when a sync job completes (success or failure).
    """
    logger.info(f"Airbyte webhook received: status={payload.status}, job_id={payload.job_id}")

    if payload.status == "succeeded":
        logger.info(f"Airbyte sync succeeded: {payload.records_synced} records synced")

        # Log the successful sync
        try:
            await db.execute(text("""
                INSERT INTO audit_logs (action, actor, details, timestamp)
                VALUES ('airbyte_sync', 'system', :details, NOW())
            """), {
                "details": f'{{"job_id": "{payload.job_id}", "records": {payload.records_synced or 0}, "status": "succeeded"}}'
            })
            await db.commit()
        except Exception as e:
            logger.warning(f"Could not log Airbyte sync: {str(e)}")

        return {
            "status": "acknowledged",
            "message": "Sync completion recorded",
            "job_id": payload.job_id,
            "records_synced": payload.records_synced
        }

    elif payload.status == "failed":
        logger.error(f"Airbyte sync failed: job_id={payload.job_id}")

        return {
            "status": "acknowledged",
            "message": "Sync failure recorded",
            "job_id": payload.job_id,
            "alert": "Review Airbyte logs for details"
        }

    else:
        return {
            "status": "acknowledged",
            "message": f"Sync status: {payload.status}",
            "job_id": payload.job_id
        }


@router.get("/sources")
async def list_ingestion_sources():
    """
    List available data ingestion sources.
    """
    return {
        "sources": [
            {
                "id": "openfda",
                "name": "OpenFDA Drug Labels",
                "description": "FDA drug label database with dosage, indications, contraindications, and warnings",
                "api_url": "https://api.fda.gov/drug/label.json",
                "rate_limit": "240 requests/minute",
                "status": "active"
            },
            {
                "id": "airbyte",
                "name": "Airbyte CDC Pipeline",
                "description": "Continuous data capture via Airbyte connectors",
                "ui_url": "http://localhost:8000",
                "status": "configured"
            }
        ],
        "scheduler": {
            "script": "scripts/scheduler.py",
            "modes": ["daily", "full", "test", "stats"],
            "cron_example": "0 2 * * * python scripts/scheduler.py --mode daily"
        }
    }
