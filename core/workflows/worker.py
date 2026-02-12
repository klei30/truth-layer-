"""
Temporal Worker for TruthLayer Verification Workflows
Based on Temporal Python SDK documentation

Runs a worker that:
- Polls for workflow tasks from Temporal server
- Executes verification workflows
- Handles activities (verification, expert review, etc.)

NOTE: This module avoids importing loguru at module level to prevent
Temporal sandbox restrictions from blocking workflow validation.
Loguru calls datetime.now() on import which violates determinism rules.
"""
import asyncio
from typing import Optional

# Try to import Temporal, provide fallback if not installed
try:
    from temporalio.client import Client
    from temporalio.worker import Worker
    from temporalio.worker.workflow_sandbox import (
        SandboxedWorkflowRunner,
        SandboxRestrictions,
    )
    TEMPORAL_AVAILABLE = True
except ImportError:
    TEMPORAL_AVAILABLE = False
    Client = None
    Worker = None
    SandboxedWorkflowRunner = None
    SandboxRestrictions = None


def _get_logger():
    """Lazy logger import to avoid Temporal sandbox issues."""
    from loguru import logger
    return logger


def _get_settings():
    """Lazy settings import to avoid Temporal sandbox issues."""
    from config import settings
    return settings


# Task queue name
TASK_QUEUE = "truthlayer-verification"

# Global client instance
_temporal_client: Optional[Client] = None


async def get_temporal_client() -> Optional[Client]:
    """Get or create Temporal client."""
    global _temporal_client
    logger = _get_logger()

    if not TEMPORAL_AVAILABLE:
        logger.warning("Temporal not available")
        return None

    if _temporal_client is None:
        try:
            settings = _get_settings()
            _temporal_client = await Client.connect(
                settings.temporal_host if hasattr(settings, 'temporal_host') else "localhost:7233",
                namespace=settings.temporal_namespace if hasattr(settings, 'temporal_namespace') else "default"
            )
            logger.info("Connected to Temporal server")
        except Exception as e:
            logger.error(f"Failed to connect to Temporal: {e}")
            return None

    return _temporal_client


async def start_worker(stop_event: Optional[asyncio.Event] = None):
    """
    Start the Temporal worker.

    Args:
        stop_event: Optional event to signal worker shutdown
    """
    logger = _get_logger()

    if not TEMPORAL_AVAILABLE:
        logger.error("Temporal SDK not installed. Cannot start worker.")
        return

    from core.workflows.verification_workflow import (
        VerificationWorkflow,
        submit_verification_activity,
        submit_for_expert_review_activity,
        check_review_status_activity,
        process_expert_verdict_activity
    )

    client = await get_temporal_client()
    if client is None:
        logger.error("Failed to connect to Temporal server")
        return

    # Configure sandbox with passthrough modules for third-party libraries
    # These modules are only used in activities (outside sandbox), but may be
    # imported during workflow validation. Passthrough prevents sandbox restrictions.
    # See: https://docs.temporal.io/develop/python/python-sdk-sandbox
    sandbox_restrictions = SandboxRestrictions.default.with_passthrough_modules(
        "loguru",
        "pydantic",
        "pydantic_settings",
        "sqlalchemy",
        "sentence_transformers",
        "spacy",
        "cleanlab",
        "redis",
        "elasticsearch",
    )

    # Create worker with custom sandbox configuration
    worker = Worker(
        client,
        task_queue=TASK_QUEUE,
        workflows=[VerificationWorkflow],
        activities=[
            submit_verification_activity,
            submit_for_expert_review_activity,
            check_review_status_activity,
            process_expert_verdict_activity
        ],
        workflow_runner=SandboxedWorkflowRunner(
            restrictions=sandbox_restrictions
        ),
    )

    logger.info(f"Starting Temporal worker on task queue: {TASK_QUEUE}")

    if stop_event:
        async with worker:
            await stop_event.wait()
    else:
        await worker.run()


async def execute_verification_workflow(
    claim: str,
    domain: str = "pharma",
    context: Optional[dict] = None,
    priority: str = "normal",
    timeout_hours: int = 24
) -> Optional[dict]:
    """
    Execute a verification workflow.

    This is the main entry point for async verification.

    Args:
        claim: Claim text to verify
        domain: Domain (pharma, legal, etc.)
        context: Optional context
        priority: Priority level
        timeout_hours: Max hours to wait for expert review

    Returns:
        Verification result or None if Temporal unavailable
    """
    logger = _get_logger()

    if not TEMPORAL_AVAILABLE:
        logger.warning("Temporal not available, falling back to sync verification")
        from core.workflows.verification_workflow import VerificationRequest, VerificationWorkflow

        request = VerificationRequest(
            claim=claim,
            domain=domain,
            context=context,
            priority=priority,
            timeout_hours=timeout_hours
        )
        workflow = VerificationWorkflow()
        return await workflow.run(request)

    from core.workflows.verification_workflow import VerificationRequest
    import uuid

    client = await get_temporal_client()
    if client is None:
        logger.error("Failed to connect to Temporal")
        return None

    try:
        # Start workflow execution
        workflow_id = f"verification-{uuid.uuid4().hex[:8]}"

        request = VerificationRequest(
            claim=claim,
            domain=domain,
            context=context,
            priority=priority,
            timeout_hours=timeout_hours
        )

        result = await client.execute_workflow(
            "VerificationWorkflow",
            request,
            id=workflow_id,
            task_queue=TASK_QUEUE
        )

        logger.info(f"Workflow {workflow_id} completed with verdict: {result.verdict}")
        return result

    except Exception as e:
        logger.error(f"Failed to execute workflow: {e}")
        return None


# CLI entry point
if __name__ == "__main__":
    import argparse

    parser = argparse.ArgumentParser(description="TruthLayer Temporal Worker")
    parser.add_argument("--host", default="localhost:7233", help="Temporal server address")
    args = parser.parse_args()

    print(f"Starting TruthLayer worker...")
    print(f"Temporal server: {args.host}")
    print(f"Task queue: {TASK_QUEUE}")
    print("Press Ctrl+C to stop")

    try:
        asyncio.run(start_worker())
    except KeyboardInterrupt:
        print("\nWorker stopped")
