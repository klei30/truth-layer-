"""
Expert Review Manager
Coordinates between certification engine and Argilla for human-in-the-loop review

Handles:
- Submitting pending claims for review
- Tracking review status
- Processing expert verdicts
- Updating certificates based on expert decisions
"""

from typing import Dict, Any, Optional, List
from datetime import datetime
import uuid
import hashlib
from loguru import logger
from sqlalchemy.ext.asyncio import AsyncSession

from core.expert_review.argilla_client import (
    ArgillaReviewClient,
    get_argilla_client,
    PendingReview,
)
from db.models import Certificate, AuditLog, ExpertTask


class ExpertReviewManager:
    """
    Manages the expert review workflow for pending claims.

    Flow:
    1. Certification engine routes claim to expert review
    2. Manager creates PendingReview and submits to Argilla
    3. Expert reviews in Argilla UI
    4. Manager polls for completed reviews
    5. Updates certificate based on expert verdict
    """

    def __init__(self, argilla_client: Optional[ArgillaReviewClient] = None):
        """
        Initialize review manager.

        Args:
            argilla_client: Optional Argilla client (uses global if not provided)
        """
        self.argilla_client = argilla_client or get_argilla_client()
        self._pending_reviews: Dict[str, PendingReview] = {}
        logger.info("ExpertReviewManager initialized")

    async def submit_for_review(
        self,
        session: AsyncSession,
        claim: str,
        domain: str,
        evidence: List[Dict[str, Any]],
        confidence: float,
        entity_grounding: Optional[float],
        relation_preservation: Optional[float],
        risk_level: str,
        rejection_reasons: List[str],
    ) -> str:
        """
        Submit a claim for expert review.

        Args:
            session: Database session
            claim: The claim text
            domain: Domain (pharma, legal, etc.)
            evidence: Supporting evidence
            confidence: System confidence score
            entity_grounding: EG score
            relation_preservation: RP score
            risk_level: Risk assessment
            rejection_reasons: Reasons for pending status

        Returns:
            Review ID for tracking
        """
        # Generate review ID (UUID)
        review_id = str(uuid.uuid4())

        # Create pending review
        pending = PendingReview(
            review_id=review_id,
            claim_text=claim,
            evidence=evidence,
            confidence=confidence,
            entity_grounding=entity_grounding,
            relation_preservation=relation_preservation,
            risk_level=risk_level,
            rejection_reasons=rejection_reasons,
            submitted_at=datetime.utcnow(),
            domain=domain,
        )

        # Store locally
        self._pending_reviews[review_id] = pending

        # Save to database
        expert_task = ExpertTask(
            id=uuid.UUID(review_id),
            claim_text=claim,
            claim_hash=hashlib.sha256(claim.encode("utf-8")).hexdigest(),
            evidence=evidence,
            entity_grounding=entity_grounding or 0.0,
            relation_preservation=relation_preservation or 0.0,
            confidence=confidence,
            domain=domain,
            priority="high" if risk_level == "high" else "normal",
            status="pending",
        )
        session.add(expert_task)
        await session.flush()

        # Submit to Argilla
        argilla_record_id = self.argilla_client.submit_for_review(pending)

        # Update with Argilla record ID if available
        if argilla_record_id:
            expert_task.argilla_task_id = argilla_record_id
            await session.flush()

        # Create audit log
        await self._create_audit_log(
            session,
            review_id=review_id,
            action="submitted_for_review",
            details={
                "claim": claim[:200],
                "confidence": confidence,
                "risk_level": risk_level,
            },
        )

        logger.info(f"Submitted claim for expert review: {review_id}")
        return review_id

    async def process_completed_reviews(
        self, session: AsyncSession
    ) -> List[Dict[str, Any]]:
        """
        Process completed expert reviews from Argilla.

        Args:
            session: Database session

        Returns:
            List of processed review results
        """
        completed = self.argilla_client.get_completed_reviews()
        results = []

        for review in completed:
            review_id = review.get("review_id")
            if not review_id:
                continue

            pending = self._pending_reviews.get(review_id)
            if not pending:
                continue

            # Process based on verdict
            verdict = review.get("verdict")
            result = await self._process_verdict(session, pending, review)
            results.append(result)

            # Remove from pending
            del self._pending_reviews[review_id]

        if results:
            logger.info(f"Processed {len(results)} expert reviews")

        return results

    async def _process_verdict(
        self, session: AsyncSession, pending: PendingReview, review: Dict[str, Any]
    ) -> Dict[str, Any]:
        """Process a single expert verdict."""
        verdict = review.get("verdict")
        expert_notes = review.get("expert_notes", "")
        risk_assessment = review.get("risk_assessment", pending.risk_level)
        confidence_override = (
            review.get("confidence_override", 3) / 5.0
        )  # Convert 1-5 to 0-1

        result = {
            "review_id": pending.review_id,
            "claim": pending.claim_text,
            "verdict": verdict,
            "expert_notes": expert_notes,
        }

        if verdict == "APPROVE":
            # Create certificate
            from core.certification import ProofGenerator

            proof_gen = ProofGenerator()

            certificate_data = proof_gen.create_certificate_data(
                claim=pending.claim_text,
                verdict="certified",
                evidence=pending.evidence,
                entity_grounding=pending.entity_grounding,
                relation_preservation=pending.relation_preservation,
                confidence=confidence_override,
                domain=pending.domain,
                risk_level=risk_assessment.lower() if risk_assessment else "medium",
                expert_reviewed=True,
                expert_notes=expert_notes,
            )

            certificate = Certificate(**certificate_data)
            session.add(certificate)
            await session.flush()

            result["certificate_id"] = certificate.id
            result["status"] = "certified"

            await self._create_audit_log(
                session,
                review_id=pending.review_id,
                action="expert_approved",
                details={
                    "certificate_id": certificate.id,
                    "expert_notes": expert_notes[:200] if expert_notes else None,
                },
            )

        elif verdict == "REJECT":
            result["status"] = "rejected"
            result["rejection_reason"] = expert_notes or "Rejected by expert review"

            await self._create_audit_log(
                session,
                review_id=pending.review_id,
                action="expert_rejected",
                details={"expert_notes": expert_notes[:200] if expert_notes else None},
            )

        else:  # NEEDS_INFO
            result["status"] = "needs_info"
            result["follow_up"] = expert_notes

            await self._create_audit_log(
                session,
                review_id=pending.review_id,
                action="expert_needs_info",
                details={"expert_notes": expert_notes[:200] if expert_notes else None},
            )

        await session.commit()
        return result

    async def _create_audit_log(
        self,
        session: AsyncSession,
        review_id: str,
        action: str,
        details: Dict[str, Any],
    ):
        """Create audit log entry for review actions."""
        log = AuditLog(
            certificate_id=review_id,  # Using review_id as reference
            action=action,
            actor="expert_review_system",
            details=details,
        )
        session.add(log)

    def get_pending_count(self) -> int:
        """Get count of pending reviews."""
        return len(self._pending_reviews)

    def get_pending_reviews(self) -> List[Dict[str, Any]]:
        """Get list of pending reviews."""
        return [
            {
                "review_id": p.review_id,
                "claim": p.claim_text[:100],
                "confidence": p.confidence,
                "risk_level": p.risk_level,
                "submitted_at": p.submitted_at.isoformat(),
            }
            for p in self._pending_reviews.values()
        ]


# Global instance
_review_manager: Optional[ExpertReviewManager] = None


def get_review_manager() -> ExpertReviewManager:
    """Get or create global review manager instance."""
    global _review_manager
    if _review_manager is None:
        _review_manager = ExpertReviewManager()
    return _review_manager
