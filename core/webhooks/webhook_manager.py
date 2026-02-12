"""
TruthLayer Webhook Manager
Handles webhook notifications for certification events
"""
import asyncio
import hashlib
import hmac
import json
import time
from datetime import datetime
from typing import Any, Dict, List, Optional
from enum import Enum

import httpx
from loguru import logger
from pydantic import BaseModel, Field, HttpUrl


class WebhookEventType(str, Enum):
    """Types of webhook events"""
    CERTIFICATION_COMPLETED = "certification.completed"
    CERTIFICATION_CERTIFIED = "certification.certified"
    CERTIFICATION_REJECTED = "certification.rejected"
    CERTIFICATION_PENDING_REVIEW = "certification.pending_review"
    EXPERT_REVIEW_COMPLETED = "expert_review.completed"
    BATCH_COMPLETED = "batch.completed"


class WebhookPayload(BaseModel):
    """Webhook payload structure"""
    event_type: str
    event_id: str
    timestamp: str
    data: Dict[str, Any]


class WebhookConfig(BaseModel):
    """Webhook configuration for a subscriber"""
    url: HttpUrl
    secret: Optional[str] = None
    events: List[WebhookEventType] = Field(default_factory=lambda: list(WebhookEventType))
    enabled: bool = True
    retry_count: int = 3
    timeout_seconds: int = 30


class WebhookManager:
    """
    Manages webhook subscriptions and notifications.

    Features:
    - Event-based webhook delivery
    - HMAC signature verification
    - Automatic retries with exponential backoff
    - Async delivery to avoid blocking
    """

    def __init__(self):
        self._webhooks: Dict[str, WebhookConfig] = {}
        self._http_client: Optional[httpx.AsyncClient] = None

    async def _get_client(self) -> httpx.AsyncClient:
        """Get or create HTTP client."""
        if self._http_client is None or self._http_client.is_closed:
            self._http_client = httpx.AsyncClient(timeout=30.0)
        return self._http_client

    async def close(self):
        """Close HTTP client."""
        if self._http_client and not self._http_client.is_closed:
            await self._http_client.aclose()

    def register_webhook(
        self,
        webhook_id: str,
        url: str,
        secret: Optional[str] = None,
        events: Optional[List[WebhookEventType]] = None
    ) -> WebhookConfig:
        """
        Register a webhook subscription.

        Args:
            webhook_id: Unique identifier for the webhook
            url: URL to send webhook notifications to
            secret: Optional secret for HMAC signature
            events: List of events to subscribe to (all by default)

        Returns:
            WebhookConfig for the registered webhook
        """
        config = WebhookConfig(
            url=url,
            secret=secret,
            events=events or list(WebhookEventType),
            enabled=True
        )
        self._webhooks[webhook_id] = config
        logger.info(f"Registered webhook {webhook_id} for URL: {url}")
        return config

    def unregister_webhook(self, webhook_id: str) -> bool:
        """Unregister a webhook."""
        if webhook_id in self._webhooks:
            del self._webhooks[webhook_id]
            logger.info(f"Unregistered webhook {webhook_id}")
            return True
        return False

    def _generate_signature(self, payload: str, secret: str) -> str:
        """Generate HMAC-SHA256 signature for payload."""
        return hmac.new(
            secret.encode('utf-8'),
            payload.encode('utf-8'),
            hashlib.sha256
        ).hexdigest()

    def _create_payload(
        self,
        event_type: WebhookEventType,
        data: Dict[str, Any]
    ) -> WebhookPayload:
        """Create a webhook payload."""
        event_id = hashlib.sha256(
            f"{event_type}-{time.time_ns()}".encode()
        ).hexdigest()[:16]

        return WebhookPayload(
            event_type=event_type.value,
            event_id=event_id,
            timestamp=datetime.utcnow().isoformat() + "Z",
            data=data
        )

    async def _send_webhook(
        self,
        webhook_id: str,
        config: WebhookConfig,
        payload: WebhookPayload
    ) -> bool:
        """
        Send webhook notification with retries.

        Returns:
            True if delivery succeeded, False otherwise
        """
        client = await self._get_client()
        payload_json = payload.model_dump_json()

        headers = {
            "Content-Type": "application/json",
            "X-TruthLayer-Event": payload.event_type,
            "X-TruthLayer-Event-ID": payload.event_id,
            "X-TruthLayer-Timestamp": payload.timestamp,
        }

        # Add signature if secret is configured
        if config.secret:
            signature = self._generate_signature(payload_json, config.secret)
            headers["X-TruthLayer-Signature"] = f"sha256={signature}"

        # Retry with exponential backoff
        for attempt in range(config.retry_count):
            try:
                response = await client.post(
                    str(config.url),
                    content=payload_json,
                    headers=headers,
                    timeout=config.timeout_seconds
                )

                if response.status_code in (200, 201, 202, 204):
                    logger.info(
                        f"Webhook {webhook_id} delivered successfully: "
                        f"{payload.event_type} -> {config.url}"
                    )
                    return True
                else:
                    logger.warning(
                        f"Webhook {webhook_id} returned {response.status_code}: "
                        f"{response.text[:200]}"
                    )

            except httpx.TimeoutException:
                logger.warning(
                    f"Webhook {webhook_id} timeout (attempt {attempt + 1}/{config.retry_count})"
                )
            except httpx.RequestError as e:
                logger.warning(
                    f"Webhook {webhook_id} request error (attempt {attempt + 1}): {str(e)}"
                )
            except Exception as e:
                logger.error(f"Webhook {webhook_id} unexpected error: {str(e)}")

            # Exponential backoff: 1s, 2s, 4s, ...
            if attempt < config.retry_count - 1:
                await asyncio.sleep(2 ** attempt)

        logger.error(
            f"Webhook {webhook_id} delivery failed after {config.retry_count} attempts"
        )
        return False

    async def notify(
        self,
        event_type: WebhookEventType,
        data: Dict[str, Any]
    ) -> Dict[str, bool]:
        """
        Notify all subscribed webhooks of an event.

        Args:
            event_type: Type of event
            data: Event data

        Returns:
            Dictionary of webhook_id -> delivery success
        """
        payload = self._create_payload(event_type, data)
        results = {}

        # Find webhooks subscribed to this event
        tasks = []
        for webhook_id, config in self._webhooks.items():
            if config.enabled and event_type in config.events:
                tasks.append((
                    webhook_id,
                    self._send_webhook(webhook_id, config, payload)
                ))

        if not tasks:
            logger.debug(f"No webhooks registered for event: {event_type}")
            return {}

        # Execute webhook deliveries concurrently
        delivery_tasks = [task for _, task in tasks]
        webhook_ids = [wid for wid, _ in tasks]

        delivery_results = await asyncio.gather(*delivery_tasks, return_exceptions=True)

        for webhook_id, result in zip(webhook_ids, delivery_results):
            if isinstance(result, Exception):
                logger.error(f"Webhook {webhook_id} raised exception: {result}")
                results[webhook_id] = False
            else:
                results[webhook_id] = result

        return results

    async def notify_certification_completed(
        self,
        certificate_id: Optional[str],
        verdict: str,
        claim: str,
        confidence: float,
        domain: str,
        **extra_data
    ):
        """
        Convenience method to notify about certification completion.
        """
        # Determine specific event type based on verdict
        event_type = WebhookEventType.CERTIFICATION_COMPLETED
        if verdict == "certified":
            event_type = WebhookEventType.CERTIFICATION_CERTIFIED
        elif verdict == "rejected":
            event_type = WebhookEventType.CERTIFICATION_REJECTED
        elif verdict == "pending_review":
            event_type = WebhookEventType.CERTIFICATION_PENDING_REVIEW

        data = {
            "certificate_id": certificate_id,
            "verdict": verdict,
            "claim": claim,
            "confidence": confidence,
            "domain": domain,
            **extra_data
        }

        # Send both specific and general events
        await self.notify(event_type, data)
        if event_type != WebhookEventType.CERTIFICATION_COMPLETED:
            await self.notify(WebhookEventType.CERTIFICATION_COMPLETED, data)

    async def notify_batch_completed(
        self,
        batch_id: str,
        total_claims: int,
        certified_count: int,
        rejected_count: int,
        pending_review_count: int,
        processing_time_seconds: float
    ):
        """Notify about batch certification completion."""
        await self.notify(
            WebhookEventType.BATCH_COMPLETED,
            {
                "batch_id": batch_id,
                "total_claims": total_claims,
                "certified_count": certified_count,
                "rejected_count": rejected_count,
                "pending_review_count": pending_review_count,
                "processing_time_seconds": processing_time_seconds
            }
        )


# Global webhook manager instance
_webhook_manager: Optional[WebhookManager] = None


def get_webhook_manager() -> WebhookManager:
    """Get or create the global webhook manager."""
    global _webhook_manager
    if _webhook_manager is None:
        _webhook_manager = WebhookManager()
    return _webhook_manager
