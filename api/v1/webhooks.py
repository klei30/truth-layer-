"""
API Endpoints: Webhook Management
Register, list, and manage webhook subscriptions
"""
from fastapi import APIRouter, HTTPException
from pydantic import BaseModel, Field, HttpUrl
from typing import List, Optional, Dict
from loguru import logger

from core.webhooks import get_webhook_manager, WebhookEventType, WebhookConfig

router = APIRouter(prefix="/v1/webhooks", tags=["webhooks"])


class WebhookRegisterRequest(BaseModel):
    """Request to register a new webhook"""
    url: HttpUrl = Field(..., description="URL to receive webhook notifications")
    secret: Optional[str] = Field(None, description="Secret for HMAC signature verification")
    events: Optional[List[str]] = Field(
        None,
        description="List of event types to subscribe to (all if not specified)"
    )

    model_config = {
        "json_schema_extra": {
            "example": {
                "url": "https://example.com/webhooks/truthlayer",
                "secret": "your-webhook-secret",
                "events": ["certification.certified", "certification.rejected"]
            }
        }
    }


class WebhookResponse(BaseModel):
    """Response with webhook details"""
    webhook_id: str
    url: str
    events: List[str]
    enabled: bool


class WebhookListResponse(BaseModel):
    """Response with list of webhooks"""
    webhooks: List[WebhookResponse]
    count: int


class WebhookTestRequest(BaseModel):
    """Request to test a webhook"""
    url: HttpUrl = Field(..., description="URL to test")
    secret: Optional[str] = Field(None, description="Secret for signature")


class WebhookTestResponse(BaseModel):
    """Response from webhook test"""
    success: bool
    status_code: Optional[int] = None
    message: str


@router.post("/register", response_model=WebhookResponse)
async def register_webhook(request: WebhookRegisterRequest):
    """
    Register a new webhook subscription.

    **Webhook Events:**
    - `certification.completed` - Any certification completes
    - `certification.certified` - Claim is certified
    - `certification.rejected` - Claim is rejected
    - `certification.pending_review` - Claim needs expert review
    - `expert_review.completed` - Expert review is completed
    - `batch.completed` - Batch certification completes

    **Signature Verification:**
    If a secret is provided, webhooks will include an `X-TruthLayer-Signature` header
    with an HMAC-SHA256 signature of the payload. Verify this to ensure authenticity.

    **Headers sent with webhooks:**
    - `X-TruthLayer-Event`: Event type
    - `X-TruthLayer-Event-ID`: Unique event ID
    - `X-TruthLayer-Timestamp`: ISO timestamp
    - `X-TruthLayer-Signature`: HMAC signature (if secret configured)
    """
    import hashlib
    import time

    # Generate unique webhook ID
    webhook_id = hashlib.sha256(
        f"{request.url}-{time.time_ns()}".encode()
    ).hexdigest()[:12]

    # Parse events
    events = None
    if request.events:
        try:
            events = [WebhookEventType(e) for e in request.events]
        except ValueError as e:
            valid_events = [e.value for e in WebhookEventType]
            raise HTTPException(
                status_code=400,
                detail=f"Invalid event type. Valid events: {valid_events}"
            )

    # Register webhook
    manager = get_webhook_manager()
    config = manager.register_webhook(
        webhook_id=webhook_id,
        url=str(request.url),
        secret=request.secret,
        events=events
    )

    logger.info(f"Registered webhook {webhook_id} for {request.url}")

    return WebhookResponse(
        webhook_id=webhook_id,
        url=str(config.url),
        events=[e.value for e in config.events],
        enabled=config.enabled
    )


@router.get("/", response_model=WebhookListResponse)
async def list_webhooks():
    """
    List all registered webhooks.

    Returns basic information about each webhook without exposing secrets.
    """
    manager = get_webhook_manager()

    webhooks = []
    for webhook_id, config in manager._webhooks.items():
        webhooks.append(WebhookResponse(
            webhook_id=webhook_id,
            url=str(config.url),
            events=[e.value for e in config.events],
            enabled=config.enabled
        ))

    return WebhookListResponse(
        webhooks=webhooks,
        count=len(webhooks)
    )


@router.delete("/{webhook_id}")
async def unregister_webhook(webhook_id: str):
    """
    Unregister a webhook subscription.
    """
    manager = get_webhook_manager()

    if manager.unregister_webhook(webhook_id):
        return {"message": f"Webhook {webhook_id} unregistered successfully"}
    else:
        raise HTTPException(
            status_code=404,
            detail=f"Webhook {webhook_id} not found"
        )


@router.post("/test", response_model=WebhookTestResponse)
async def test_webhook(request: WebhookTestRequest):
    """
    Test a webhook URL by sending a test event.

    Sends a test payload to verify the webhook endpoint is reachable
    and configured correctly.
    """
    import httpx
    import hashlib
    import time
    from datetime import datetime

    # Create test payload
    test_payload = {
        "event_type": "test",
        "event_id": hashlib.sha256(str(time.time_ns()).encode()).hexdigest()[:16],
        "timestamp": datetime.utcnow().isoformat() + "Z",
        "data": {
            "message": "This is a test webhook from TruthLayer",
            "test": True
        }
    }

    payload_json = str(test_payload)

    headers = {
        "Content-Type": "application/json",
        "X-TruthLayer-Event": "test",
        "X-TruthLayer-Event-ID": test_payload["event_id"],
        "X-TruthLayer-Timestamp": test_payload["timestamp"],
    }

    # Add signature if secret provided
    if request.secret:
        import hmac
        signature = hmac.new(
            request.secret.encode('utf-8'),
            payload_json.encode('utf-8'),
            hashlib.sha256
        ).hexdigest()
        headers["X-TruthLayer-Signature"] = f"sha256={signature}"

    try:
        async with httpx.AsyncClient(timeout=10.0) as client:
            response = await client.post(
                str(request.url),
                json=test_payload,
                headers=headers
            )

            if response.status_code in (200, 201, 202, 204):
                return WebhookTestResponse(
                    success=True,
                    status_code=response.status_code,
                    message="Webhook test successful"
                )
            else:
                return WebhookTestResponse(
                    success=False,
                    status_code=response.status_code,
                    message=f"Webhook returned status {response.status_code}"
                )

    except httpx.TimeoutException:
        return WebhookTestResponse(
            success=False,
            message="Webhook request timed out"
        )
    except httpx.RequestError as e:
        return WebhookTestResponse(
            success=False,
            message=f"Request error: {str(e)}"
        )
    except Exception as e:
        return WebhookTestResponse(
            success=False,
            message=f"Unexpected error: {str(e)}"
        )


@router.get("/events")
async def list_webhook_events():
    """
    List all available webhook event types.
    """
    return {
        "events": [
            {
                "type": e.value,
                "description": _get_event_description(e)
            }
            for e in WebhookEventType
        ]
    }


def _get_event_description(event: WebhookEventType) -> str:
    """Get description for an event type."""
    descriptions = {
        WebhookEventType.CERTIFICATION_COMPLETED: "Triggered when any certification completes",
        WebhookEventType.CERTIFICATION_CERTIFIED: "Triggered when a claim is certified",
        WebhookEventType.CERTIFICATION_REJECTED: "Triggered when a claim is rejected",
        WebhookEventType.CERTIFICATION_PENDING_REVIEW: "Triggered when a claim is sent for expert review",
        WebhookEventType.EXPERT_REVIEW_COMPLETED: "Triggered when an expert completes a review",
        WebhookEventType.BATCH_COMPLETED: "Triggered when a batch certification completes",
    }
    return descriptions.get(event, "No description available")
