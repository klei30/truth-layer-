# Temporal Workflow module for async human review routing
#
# NOTE: This module is kept minimal to avoid Temporal sandbox issues.
# The workflow sandbox restricts certain operations (datetime.now, pathlib, etc.)
# so we avoid importing modules that trigger those at import time.
#
# Worker functions should be imported directly from core.workflows.worker
# when needed outside the sandbox (e.g., in the API or CLI).

from core.workflows.verification_workflow import (
    VerificationWorkflow,
    VerificationRequest,
    VerificationResult,
    TEMPORAL_AVAILABLE,
)

# Only export workflow-related items that are sandbox-safe
__all__ = [
    "VerificationWorkflow",
    "VerificationRequest",
    "VerificationResult",
    "TEMPORAL_AVAILABLE",
]


# Lazy imports for worker functions - only load when actually needed
def get_worker_functions():
    """Get worker functions lazily to avoid sandbox issues."""
    from core.workflows.worker import start_worker, get_temporal_client, execute_verification_workflow
    return start_worker, get_temporal_client, execute_verification_workflow
