"""
TruthLayer Neo4j Certification Engine
100% Accurate fact verification using Neo4j exact matching
NO LLM - Pure graph database queries for zero hallucinations
"""
from typing import Dict, Any, Optional
from sqlalchemy.ext.asyncio import AsyncSession
from loguru import logger
import time

from core.verification import get_neo4j_matcher
from core.certification import ProofGenerator
from core.expert_review.review_manager import get_review_manager
from db.models import Certificate, AuditLog
from config import settings

# Prometheus metrics (optional)
try:
    from core.metrics import (
        record_certification,
        record_certification_error,
        record_expert_review_submitted,
    )
    METRICS_AVAILABLE = True
except ImportError:
    METRICS_AVAILABLE = False


class Neo4jCertificationEngine:
    """
    Neo4j-based Certification Engine for 100% accurate verification.

    Flow:
    1. Parse claim using rule-based parser (no LLM)
    2. Execute exact Cypher query against Neo4j
    3. If exact match found → CERTIFY (confidence = 1.0)
    4. If no exact match but similar found → PENDING_REVIEW
    5. If no match at all → REJECT (confidence = 0.0)
    6. Generate proof for certified claims

    Key Benefits:
    - 100% precision (no false positives)
    - Deterministic (same claim always gets same result)
    - Explainable (exact graph path returned as evidence)
    - Fast (indexed graph lookups)
    - No hallucinations (if path doesn't exist, returns empty)
    """

    def __init__(self):
        """Initialize Neo4j certification engine"""
        self.neo4j_matcher = get_neo4j_matcher()
        self.proof_generator = ProofGenerator()

    async def certify(
        self,
        session: AsyncSession,
        claim: str,
        domain: str = "pharma",
        context: Optional[Dict[str, Any]] = None
    ) -> Dict[str, Any]:
        """
        Main certification workflow using Neo4j exact matching.

        Args:
            session: Database session
            claim: Claim text to verify
            domain: Domain (pharma, finance, etc.)
            context: Optional additional context

        Returns:
            Dictionary with certification result
        """
        start_time = time.perf_counter()
        logger.info(f"=" * 80)
        logger.info(f"Neo4j Certification - Claim: {claim}")
        logger.info(f"=" * 80)

        # Domain check
        if domain != "pharma":
            logger.warning(f"Domain '{domain}' not supported yet - only 'pharma' available")
            return self._create_rejection_response(
                claim=claim,
                domain=domain,
                confidence=0.0,
                rejection_reasons=[f"Domain '{domain}' not yet supported. Only 'pharma' is available."]
            )

        try:
            # Step 1: Execute Neo4j exact matching
            logger.info("Step 1: Executing exact Neo4j matching...")
            verification_result = self.neo4j_matcher.verify_claim(claim)

            logger.info(f"  Verdict: {verification_result.verdict}")
            logger.info(f"  Confidence: {verification_result.confidence}")
            logger.info(f"  Source: {verification_result.source}")

            # Step 2: Handle result based on verdict
            if verification_result.verdict == "certified":
                # EXACT MATCH FOUND - Auto-certify
                logger.success("CERTIFIED: Exact match found in Neo4j knowledge graph")

                certificate_data = self.proof_generator.create_certificate_data(
                    claim=claim,
                    verdict="certified",
                    evidence=verification_result.evidence,
                    entity_grounding=1.0,  # Perfect grounding for exact match
                    relation_preservation=1.0,  # Perfect preservation for exact match
                    confidence=1.0,  # 100% confidence for exact match
                    domain=domain,
                    risk_level="low"
                )

                # Save certificate to database
                certificate = await self._save_certificate(session, certificate_data)

                # Create audit log
                await self._create_audit_log(
                    session,
                    certificate_id=certificate.id,
                    action="certified",
                    actor="neo4j_exact_match",
                    details={
                        "confidence": 1.0,
                        "source": "neo4j_exact_match",
                        "evidence_count": len(verification_result.evidence)
                    }
                )

                await session.commit()

                # Record metrics
                if METRICS_AVAILABLE:
                    duration = time.perf_counter() - start_time
                    record_certification(
                        domain=domain,
                        verdict="certified",
                        duration=duration,
                        confidence=1.0,
                        entity_grounding=1.0,
                        relation_preservation=1.0
                    )

                logger.success(f"Certificate ID: {certificate.id}")
                logger.success(f"Proof Hash: {certificate.proof_hash}")

                return {
                    "certificate_id": certificate.id,
                    "verdict": "certified",
                    "confidence": 1.0,
                    "entity_grounding": 1.0,
                    "relation_preservation": 1.0,
                    "confidence_components": {"neo4j_exact_match": 1.0},
                    "evidence": verification_result.evidence,
                    "requires_expert": False,
                    "risk_level": "low",
                    "rejection_reasons": [],
                    "proof_hash": certificate.proof_hash,
                    "source": "neo4j_exact_match"
                }

            elif verification_result.verdict == "pending_review":
                # SIMILAR FACTS FOUND - Route to expert review
                logger.info("PENDING REVIEW: Similar facts found, routing to expert")

                review_manager = get_review_manager()
                review_id = await review_manager.submit_for_review(
                    session=session,
                    claim=claim,
                    domain=domain,
                    evidence=verification_result.evidence,
                    confidence=verification_result.confidence,
                    entity_grounding=verification_result.confidence,
                    relation_preservation=verification_result.confidence,
                    risk_level="medium",
                    rejection_reasons=[verification_result.reason or "No exact match - requires expert verification"]
                )
                await session.commit()

                logger.info(f"Review ID: {review_id}")

                # Record metrics
                if METRICS_AVAILABLE:
                    duration = time.perf_counter() - start_time
                    record_certification(
                        domain=domain,
                        verdict="pending_review",
                        duration=duration,
                        confidence=verification_result.confidence,
                        entity_grounding=verification_result.confidence,
                        relation_preservation=verification_result.confidence
                    )
                    record_expert_review_submitted(domain=domain, risk_level="medium")

                return {
                    "certificate_id": None,
                    "review_id": review_id,
                    "verdict": "pending_review",
                    "confidence": verification_result.confidence,
                    "entity_grounding": verification_result.confidence,
                    "relation_preservation": verification_result.confidence,
                    "confidence_components": {"similarity": verification_result.confidence},
                    "evidence": verification_result.evidence,
                    "requires_expert": True,
                    "risk_level": "medium",
                    "rejection_reasons": [verification_result.reason],
                    "proof_hash": None,
                    "source": verification_result.source
                }

            else:
                # NO MATCH - Reject
                logger.warning("REJECTED: No matching facts found")

                # Record metrics
                if METRICS_AVAILABLE:
                    duration = time.perf_counter() - start_time
                    record_certification(
                        domain=domain,
                        verdict="rejected",
                        duration=duration,
                        confidence=0.0,
                        entity_grounding=0.0,
                        relation_preservation=0.0
                    )

                return self._create_rejection_response(
                    claim=claim,
                    domain=domain,
                    confidence=0.0,
                    rejection_reasons=[verification_result.reason or "No supporting evidence found"]
                )

        except Exception as e:
            logger.error(f"Certification failed: {e}")
            import traceback
            traceback.print_exc()

            if METRICS_AVAILABLE:
                record_certification_error(domain=domain, error_type=type(e).__name__)

            return self._create_rejection_response(
                claim=claim,
                domain=domain,
                confidence=0.0,
                rejection_reasons=[f"System error: {str(e)}"]
            )

    def _create_rejection_response(
        self,
        claim: str,
        domain: str,
        confidence: float,
        rejection_reasons: list
    ) -> Dict[str, Any]:
        """Create a rejection response"""
        return {
            "certificate_id": None,
            "verdict": "rejected",
            "confidence": confidence,
            "entity_grounding": 0.0,
            "relation_preservation": 0.0,
            "confidence_components": {},
            "evidence": [],
            "requires_expert": False,
            "risk_level": "high",
            "rejection_reasons": rejection_reasons,
            "proof_hash": None,
            "source": "no_match"
        }

    async def _save_certificate(
        self, session: AsyncSession, certificate_data: Dict[str, Any]
    ) -> Certificate:
        """Save certificate to database"""
        db_data = {
            "id": certificate_data["certificate_id"],
            "claim_hash": certificate_data["claim_hash"],
            "claim_text": certificate_data["claim_text"],
            "verdict": certificate_data["verdict"],
            "entity_grounding": certificate_data.get("entity_grounding"),
            "relation_preservation": certificate_data.get("relation_preservation"),
            "confidence_score": certificate_data.get("confidence_score"),
            "evidence": {"items": certificate_data.get("evidence", [])},
            "proof_hash": certificate_data["proof_hash"],
            "expert_reviewed": certificate_data.get("expert_reviewed", False),
            "expert_verdict": certificate_data.get("expert_verdict"),
            "expert_notes": certificate_data.get("expert_notes"),
            "risk_level": certificate_data.get("risk_level"),
            "domain": certificate_data.get("domain", "pharma"),
            "issued_at": certificate_data["issued_at"],
            "expires_at": certificate_data["expires_at"],
        }
        certificate = Certificate(**db_data)
        session.add(certificate)
        await session.flush()
        return certificate

    async def _create_audit_log(
        self,
        session: AsyncSession,
        certificate_id: str,
        action: str,
        actor: str,
        details: Dict[str, Any]
    ):
        """Create audit log entry"""
        log = AuditLog(
            certificate_id=certificate_id,
            action=action,
            actor=actor,
            details=details
        )
        session.add(log)
        await session.flush()


# Singleton instance
_neo4j_engine: Optional[Neo4jCertificationEngine] = None


def get_neo4j_certification_engine() -> Neo4jCertificationEngine:
    """Get or create Neo4j certification engine singleton"""
    global _neo4j_engine

    if _neo4j_engine is None:
        _neo4j_engine = Neo4jCertificationEngine()

    return _neo4j_engine
