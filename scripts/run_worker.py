
import asyncio
from temporalio.client import Client
from temporalio.worker import Worker
from loguru import logger
import sys
import os

# Add project root to Python path
sys.path.append(os.path.dirname(os.path.dirname(os.path.abspath(__file__))))

from config import settings
from core.workflows.verification_workflow import (
    VerificationWorkflow,
    submit_verification_activity,
    submit_for_expert_review_activity,
    check_review_status_activity,
    process_expert_verdict_activity
)

async def run_worker():
    """Start the Temporal worker."""
    logger.info("Initializing Temporal worker...")
    
    try:
        # Connect to Temporal server
        client = await Client.connect(settings.temporal_host, namespace=settings.temporal_namespace)
        logger.info(f"Connected to Temporal at {settings.temporal_host}")

        # Run worker
        worker = Worker(
            client,
            task_queue=settings.temporal_task_queue,
            workflows=[VerificationWorkflow],
            activities=[
                submit_verification_activity,
                submit_for_expert_review_activity,
                check_review_status_activity,
                process_expert_verdict_activity
            ],
        )

        logger.info(f"Worker started on queue: {settings.temporal_task_queue}")
        await worker.run()
        
    except Exception as e:
        logger.error(f"Worker failed: {e}")
        sys.exit(1)

if __name__ == "__main__":
    try:
        asyncio.run(run_worker())
    except KeyboardInterrupt:
        logger.info("Worker stopped by user")
