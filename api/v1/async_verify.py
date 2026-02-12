"""
Async Verification API Endpoint
Provides non-blocking verification with expert review via Temporal workflows
"""
from fastapi import APIRouter, HTTPException, Depends, BackgroundTasks
from pydantic import BaseModel, Field
from typing import Optional, Dict, Any, List
from datetime import datetime
from loguru import logger

from api.schemas import CertifyRequest
from core.workflows.worker import execute_verification_workflow, TEMPORAL_AVAILABLE


router = APIRouter(prefix="/v1", tags=["Async Verification"])


class AsyncVerifyRequest(BaseModel):
    """Request for async verification."""
    claim: str = Field(..., min_length=10, max_length=5000)
    domain: str = Field(default="pharma")
    context: Optional[Dict[str, Any]] = None
    priority: str = Field(default="normal")
    timeout_hours: int = Field(default=24, ge=1, le=168)  # 1 hour to 1 week
    callback_url: Optional[str] = Field(None, description="Webhook URL for completion notification")


class AsyncVerifyResponse(BaseModel):
    """Response for async verification."""
    workflow_id: str
    status: str  # started, completed, failed
    message: str
    result: Optional[Dict[str, Any]] = None


class PendingReviewsResponse(BaseModel):
    """Response for pending reviews list."""
    count: int
    reviews: List[Dict[str, Any]]


@router.post("/verify/async", response_model=AsyncVerifyResponse)
async def submit_async_verification(
    request: AsyncVerifyRequest,
    background_tasks: BackgroundTasks
):
    """
    Submit a claim for async verification with expert review.

    This endpoint:
    1. Starts a Temporal workflow
    2. Returns immediately with a workflow ID
    3. Workflow handles verification and expert review asynchronously
    4. Results can be retrieved later via GET endpoint

    Use this for claims that may require human review.
    """
    import uuid

    workflow_id = f"verify-{uuid.uuid4().hex[:8]}"

    if not TEMPORAL_AVAILABLE:
        # Fallback to synchronous execution
        logger.warning("Temporal not available, running synchronously")

        try:
            result = await execute_verification_workflow(
                claim=request.claim,
                domain=request.domain,
                context=request.context,
                priority=request.priority,
                timeout_hours=request.timeout_hours
            )

            return AsyncVerifyResponse(
                workflow_id=workflow_id,
                status="completed",
                message="Verification completed (sync fallback)",
                result=result if isinstance(result, dict) else result.__dict__ if result else None
            )
        except Exception as e:
            logger.error(f"Sync verification failed: {e}")
            raise HTTPException(status_code=500, detail=str(e))

    # Start Temporal workflow in background
    try:
        from core.workflows.worker import get_temporal_client, TASK_QUEUE
        from core.workflows.verification_workflow import VerificationRequest
        
        client = await get_temporal_client()
        if not client:
             raise HTTPException(status_code=500, detail="Could not connect to Temporal")

        request_internal = VerificationRequest(
            claim=request.claim,
            domain=request.domain,
            context=request.context,
            priority=request.priority,
            timeout_hours=request.timeout_hours
        )

        handle = await client.start_workflow(
            "VerificationWorkflow",
            request_internal,
            id=workflow_id,
            task_queue=TASK_QUEUE
        )

        return AsyncVerifyResponse(
            workflow_id=workflow_id,
            status="started",
            message="Verification workflow started asynchronously",
            result=None
        )

    except Exception as e:
        logger.error(f"Workflow start failed: {e}")
        return AsyncVerifyResponse(
            workflow_id=workflow_id,
            status="failed",
            message=f"Failed to start verification: {str(e)}",
            result=None
        )


@router.get("/verify/pending", response_model=PendingReviewsResponse)
async def get_pending_reviews():
    """
    Get list of claims pending expert review.

    Returns claims that have been routed to Argilla for human review.
    """
    from core.expert_review import get_review_manager

    manager = get_review_manager()
    pending = manager.get_pending_reviews()

    return PendingReviewsResponse(
        count=len(pending),
        reviews=pending
    )


@router.post("/verify/process-reviews")
async def process_completed_reviews():
    """
    Process completed expert reviews from Argilla.

    Polls Argilla for completed reviews and updates certificates.
    """
    from core.expert_review import get_review_manager
    from db.session import get_db, AsyncSessionLocal

    manager = get_review_manager()

    async with AsyncSessionLocal() as session:
        results = await manager.process_completed_reviews(session)

    return {
        "processed_count": len(results),
        "results": results
    }


@router.get("/system/temporal-status")
async def get_temporal_status():
    """Check Temporal connection status."""
    from core.workflows.worker import get_temporal_client

    client = await get_temporal_client()

    return {
        "temporal_available": TEMPORAL_AVAILABLE,
        "connected": client is not None,
        "task_queue": "truthlayer-verification"
    }
