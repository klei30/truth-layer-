"""
Temporal Workflow for Async Verification with Human Review
Based on Temporal Python SDK documentation

Implements async workflow for claims that require expert review:
1. Submit claim for verification
2. If auto-certified, return immediately
3. If pending, route to expert review via Argilla
4. Poll for expert verdict
5. Process and return final result

This enables non-blocking verification with human-in-the-loop.

NOTE: Workflow code must be deterministic. All non-deterministic operations
(database, API calls, logging) must be in activities.
"""
from datetime import timedelta
from typing import Dict, Any, Optional, List
from dataclasses import dataclass

# Try to import Temporal, provide fallback if not installed
try:
    from temporalio import workflow, activity
    from temporalio.common import RetryPolicy
    TEMPORAL_AVAILABLE = True
except ImportError:
    TEMPORAL_AVAILABLE = False

    # Create mock decorators for when Temporal is not available
    class MockWorkflow:
        @staticmethod
        def defn(cls=None, name=None):
            def decorator(c):
                return c
            return decorator(cls) if cls else decorator

        @staticmethod
        def run(fn):
            return fn

        @staticmethod
        def execute_activity(*args, **kwargs):
            pass

    class MockActivity:
        @staticmethod
        def defn(fn=None, name=None):
            def decorator(f):
                return f
            return decorator(fn) if fn else decorator

    workflow = MockWorkflow()
    activity = MockActivity()


@dataclass
class VerificationRequest:
    """Input for verification workflow."""
    claim: str
    domain: str
    context: Optional[Dict[str, Any]] = None
    priority: str = "normal"
    timeout_hours: int = 24  # Max time to wait for expert review


@dataclass
class VerificationResult:
    """Output from verification workflow."""
    certificate_id: Optional[str]
    verdict: str  # certified, rejected, pending_review, timeout
    confidence: float
    entity_grounding: Optional[float]
    relation_preservation: Optional[float]
    evidence: List[Dict[str, Any]]
    expert_reviewed: bool
    expert_notes: Optional[str]
    risk_level: str
    review_id: Optional[str]


# Activity definitions - these run outside the sandbox and can use any imports
if TEMPORAL_AVAILABLE:
    @activity.defn(name="submit_for_verification")
    async def submit_verification_activity(claim: str, domain: str, context: Optional[Dict] = None) -> Dict[str, Any]:
        """
        Activity: Submit claim for initial verification.
        Returns initial verification result (may be auto-certified or pending).
        """
        # Import inside activity to avoid sandbox issues
        from loguru import logger
        from core.certification import get_neo4j_certification_engine
        from db.session import AsyncSessionLocal

        logger.info(f"Verification activity started for claim: {claim[:50]}...")

        engine = get_neo4j_certification_engine()

        async with AsyncSessionLocal() as session:
            result = await engine.certify(
                session=session,
                claim=claim,
                domain=domain,
                context=context
            )

        logger.info(f"Verification activity completed: {result.get('verdict')}")
        return result


    @activity.defn(name="submit_for_expert_review")
    async def submit_for_expert_review_activity(
        claim: str,
        domain: str,
        evidence: List[Dict[str, Any]],
        confidence: float,
        entity_grounding: Optional[float],
        relation_preservation: Optional[float],
        risk_level: str,
        rejection_reasons: List[str]
    ) -> str:
        """
        Activity: Submit pending claim to Argilla for expert review.
        Returns review_id for tracking.
        """
        from loguru import logger
        from core.expert_review import get_review_manager
        from db.session import AsyncSessionLocal

        logger.info(f"Submitting claim for expert review: {claim[:50]}...")

        manager = get_review_manager()

        async with AsyncSessionLocal() as session:
            review_id = await manager.submit_for_review(
                session=session,
                claim=claim,
                domain=domain,
                evidence=evidence,
                confidence=confidence,
                entity_grounding=entity_grounding,
                relation_preservation=relation_preservation,
                risk_level=risk_level,
                rejection_reasons=rejection_reasons
            )

        logger.info(f"Submitted for review with ID: {review_id}")
        return review_id


    @activity.defn(name="check_review_status")
    async def check_review_status_activity(review_id: str) -> Optional[Dict[str, Any]]:
        """
        Activity: Check if expert review is complete.
        Returns review result if complete, None if still pending.
        """
        from loguru import logger
        from core.expert_review import get_argilla_client

        logger.debug(f"Checking review status for: {review_id}")

        client = get_argilla_client()
        completed = client.get_completed_reviews()

        for review in completed:
            if review.get("review_id") == review_id:
                logger.info(f"Review {review_id} completed")
                return review

        return None


    @activity.defn(name="process_expert_verdict")
    async def process_expert_verdict_activity(
        review_id: str,
        verdict: Dict[str, Any]
    ) -> Dict[str, Any]:
        """
        Activity: Process completed expert verdict and create certificate if approved.
        """
        from loguru import logger
        from core.expert_review import get_review_manager
        from db.session import AsyncSessionLocal

        logger.info(f"Processing expert verdict for review: {review_id}")

        manager = get_review_manager()

        async with AsyncSessionLocal() as session:
            results = await manager.process_completed_reviews(session)

        # Find our review result
        for result in results:
            if result.get("review_id") == review_id:
                return result

        return {"status": "not_found", "review_id": review_id}


    # Workflow definition - must be deterministic, no I/O allowed
    @workflow.defn(name="VerificationWorkflow")
    class VerificationWorkflow:
        """
        Temporal Workflow for async claim verification with human review.

        This workflow:
        1. Attempts auto-verification
        2. If pending, submits to expert review
        3. Polls for expert decision
        4. Returns final result
        """

        @workflow.run
        async def run(self, request: VerificationRequest) -> VerificationResult:
            """Execute the verification workflow."""

            # Step 1: Initial verification attempt
            initial_result = await workflow.execute_activity(
                submit_verification_activity,
                args=[request.claim, request.domain, request.context],
                start_to_close_timeout=timedelta(minutes=5),
                retry_policy=RetryPolicy(maximum_attempts=3)
            )

            # If auto-certified or rejected, return immediately
            if initial_result["verdict"] in ["certified", "rejected"]:
                return VerificationResult(
                    certificate_id=initial_result.get("certificate_id"),
                    verdict=initial_result["verdict"],
                    confidence=initial_result["confidence"],
                    entity_grounding=initial_result.get("entity_grounding"),
                    relation_preservation=initial_result.get("relation_preservation"),
                    evidence=initial_result.get("evidence", []),
                    expert_reviewed=False,
                    expert_notes=None,
                    risk_level=initial_result.get("risk_level", "unknown"),
                    review_id=None
                )

            # Step 2: Submit for expert review
            review_id = await workflow.execute_activity(
                submit_for_expert_review_activity,
                args=[
                    request.claim,
                    request.domain,
                    initial_result.get("evidence", []),
                    initial_result["confidence"],
                    initial_result.get("entity_grounding"),
                    initial_result.get("relation_preservation"),
                    initial_result.get("risk_level", "high"),
                    initial_result.get("rejection_reasons", [])
                ],
                start_to_close_timeout=timedelta(minutes=2),
                retry_policy=RetryPolicy(maximum_attempts=3)
            )

            # Step 3: Poll for expert verdict
            timeout_hours = request.timeout_hours
            poll_interval = timedelta(minutes=5)
            max_polls = int((timeout_hours * 60) / 5)

            for _ in range(max_polls):
                # Wait before polling
                await workflow.sleep(poll_interval)

                # Check for completed review
                verdict = await workflow.execute_activity(
                    check_review_status_activity,
                    args=[review_id],
                    start_to_close_timeout=timedelta(minutes=1),
                    retry_policy=RetryPolicy(maximum_attempts=2)
                )

                if verdict:
                    # Step 4: Process the verdict
                    result = await workflow.execute_activity(
                        process_expert_verdict_activity,
                        args=[review_id, verdict],
                        start_to_close_timeout=timedelta(minutes=2),
                        retry_policy=RetryPolicy(maximum_attempts=3)
                    )

                    expert_verdict = verdict.get("verdict", "UNKNOWN")
                    final_verdict = {
                        "APPROVE": "certified",
                        "REJECT": "rejected",
                        "NEEDS_INFO": "needs_info"
                    }.get(expert_verdict, "unknown")

                    return VerificationResult(
                        certificate_id=result.get("certificate_id"),
                        verdict=final_verdict,
                        confidence=verdict.get("confidence_override", 0) / 5.0,
                        entity_grounding=initial_result.get("entity_grounding"),
                        relation_preservation=initial_result.get("relation_preservation"),
                        evidence=initial_result.get("evidence", []),
                        expert_reviewed=True,
                        expert_notes=verdict.get("expert_notes"),
                        risk_level=verdict.get("risk_assessment", "medium").lower(),
                        review_id=review_id
                    )

            # Timeout - no expert response
            return VerificationResult(
                certificate_id=None,
                verdict="timeout",
                confidence=initial_result["confidence"],
                entity_grounding=initial_result.get("entity_grounding"),
                relation_preservation=initial_result.get("relation_preservation"),
                evidence=initial_result.get("evidence", []),
                expert_reviewed=False,
                expert_notes="Expert review timed out",
                risk_level=initial_result.get("risk_level", "high"),
                review_id=review_id
            )

else:
    # Fallback implementations when Temporal is not available
    async def submit_verification_activity(claim: str, domain: str, context: Optional[Dict] = None) -> Dict[str, Any]:
        from loguru import logger
        logger.warning("Temporal not available, running synchronously")
        from core.certification import get_neo4j_certification_engine
        from db.session import AsyncSessionLocal

        engine = get_neo4j_certification_engine()
        async with AsyncSessionLocal() as session:
            return await engine.certify(
                session=session,
                claim=claim,
                domain=domain,
                context=context
            )

    async def submit_for_expert_review_activity(*args, **kwargs) -> str:
        return "local-review-id"

    async def check_review_status_activity(review_id: str) -> Optional[Dict[str, Any]]:
        return None

    async def process_expert_verdict_activity(review_id: str, verdict: Dict[str, Any]) -> Dict[str, Any]:
        return {"status": "temporal_unavailable"}

    class VerificationWorkflow:
        """Fallback synchronous workflow when Temporal is unavailable."""

        async def run(self, request: VerificationRequest) -> Dict[str, Any]:
            result = await submit_verification_activity(request.claim, request.domain, request.context)
            return result
