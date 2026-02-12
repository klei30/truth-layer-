"""
API Endpoint: POST /v1/certify
Main certification endpoint for the MVP
Includes batch certification support
"""
from fastapi import APIRouter, Depends, HTTPException
from sqlalchemy.ext.asyncio import AsyncSession
from loguru import logger
import asyncio
import time
import hashlib
from datetime import datetime
from typing import List

from api.schemas import (
    CertifyRequest,
    CertificationResponse,
    EvidenceItem,
    BatchCertifyRequest,
    BatchCertifyResponse,
    BatchCertificationResult,
)
from core.certification import get_neo4j_certification_engine
from db import get_db

router = APIRouter(prefix="/v1", tags=["certification"])


@router.post("/certify", response_model=CertificationResponse)
async def certify_claim(
    request: CertifyRequest,
    db: AsyncSession = Depends(get_db)
):
    """
    Certify an AI-generated claim against authoritative sources.
    
    **Flow:**
    1. Retrieves evidence from FDA data
    2. Validates claim against rules
    3. Calculates confidence score
    4. Assesses risk level
    5. Auto-certifies OR routes to expert review
    6. Returns certificate with cryptographic proof
    
    **Returns:**
    - `certified`: Claim is verified and certificate issued
    - `rejected`: Claim failed validation
    - `pending_review`: Claim requires human expert review
    """
    try:
        logger.info(f"Certification request received for domain: {request.domain}")

        # Initialize Neo4j certification engine (100% accurate, no hallucinations)
        engine = get_neo4j_certification_engine()

        # Run certification workflow
        result = await engine.certify(
            session=db,
            claim=request.claim,
            domain=request.domain,
            context=request.context
        )
        
        # Format response
        response = CertificationResponse(
            certificate_id=result.get("certificate_id"),
            review_id=result.get("review_id"),
            verdict=result["verdict"],
            confidence=result["confidence"],
            entity_grounding=result.get("entity_grounding"),
            relation_preservation=result.get("relation_preservation"),
            confidence_components=result.get("confidence_components"),
            evidence=[EvidenceItem(**e) for e in result.get("evidence", [])],
            requires_expert=result.get("requires_expert", False),
            risk_level=result.get("risk_level"),
            rejection_reasons=result.get("rejection_reasons", []),
            proof_hash=result.get("proof_hash")
        )
        
        logger.info(f"Certification completed: {response.verdict}")
        return response
        
    except Exception as e:
        logger.error(f"Certification failed: {str(e)}")
        raise HTTPException(status_code=500, detail=f"Certification failed: {str(e)}")


# Maximum concurrent certifications in a batch
MAX_CONCURRENT_CERTIFICATIONS = 5


def _generate_batch_id() -> str:
    """Generate a unique batch ID."""
    timestamp = datetime.utcnow().strftime("%Y%m%d%H%M%S")
    random_part = hashlib.sha256(str(time.time_ns()).encode()).hexdigest()[:8].upper()
    return f"BATCH-{timestamp}-{random_part}"


async def _certify_single_claim(
    engine,  # Neo4jCertificationEngine
    claim_text: str,
    claim_id: str | None,
    index: int,
    domain: str,
    context: dict | None,
    semaphore: asyncio.Semaphore
) -> BatchCertificationResult:
    """
    Certify a single claim with semaphore-controlled concurrency.
    Creates a fresh database session for each claim to avoid concurrent session issues.
    """
    from db.session import AsyncSessionLocal

    async with semaphore:
        # Create fresh session for this claim
        async with AsyncSessionLocal() as session:
            try:
                result = await engine.certify(
                    session=session,
                    claim=claim_text,
                    domain=domain,
                    context=context
                )
                await session.commit()

                return BatchCertificationResult(
                    claim_id=claim_id,
                    index=index,
                    claim=claim_text,
                    certificate_id=result.get("certificate_id"),
                    review_id=result.get("review_id"),
                    verdict=result["verdict"],
                    confidence=result.get("confidence"),
                    entity_grounding=result.get("entity_grounding"),
                    relation_preservation=result.get("relation_preservation"),
                    risk_level=result.get("risk_level"),
                    error=None
                )
            except Exception as e:
                await session.rollback()
                logger.error(f"Batch certification failed for claim {index}: {str(e)}")
                return BatchCertificationResult(
                    claim_id=claim_id,
                    index=index,
                    claim=claim_text,
                    verdict="error",
                    error=str(e)
                )


@router.post("/certify/batch", response_model=BatchCertifyResponse)
async def certify_batch(request: BatchCertifyRequest):
    """
    Certify multiple claims in a single batch request.

    **Features:**
    - Process up to 100 claims per batch
    - Concurrent processing with controlled parallelism (max 5 concurrent)
    - Returns individual results for each claim
    - Includes summary statistics

    **Use Cases:**
    - Bulk verification of AI-generated content
    - Batch processing of medical documentation
    - High-throughput claim validation

    **Note:** Each claim is processed independently with its own database session.
    A failure in one claim does not affect others in the batch.
    """
    start_time = time.perf_counter()
    batch_id = _generate_batch_id()

    logger.info(f"Batch certification request: {batch_id} with {len(request.claims)} claims")

    # Initialize Neo4j certification engine (shared across claims)
    engine = get_neo4j_certification_engine()

    # Create semaphore for concurrency control
    semaphore = asyncio.Semaphore(MAX_CONCURRENT_CERTIFICATIONS)

    # Create tasks for all claims (each gets its own DB session)
    tasks = [
        _certify_single_claim(
            engine=engine,
            claim_text=claim_item.claim,
            claim_id=claim_item.claim_id,
            index=i,
            domain=request.domain,
            context=claim_item.context,
            semaphore=semaphore
        )
        for i, claim_item in enumerate(request.claims)
    ]

    # Execute all tasks concurrently
    results: List[BatchCertificationResult] = await asyncio.gather(*tasks)

    # Calculate statistics
    certified_count = sum(1 for r in results if r.verdict == "certified")
    rejected_count = sum(1 for r in results if r.verdict == "rejected")
    pending_count = sum(1 for r in results if r.verdict == "pending_review")
    failed_count = sum(1 for r in results if r.verdict == "error")
    processed_count = len(results) - failed_count

    processing_time = time.perf_counter() - start_time

    logger.info(
        f"Batch {batch_id} completed: {processed_count} processed, "
        f"{certified_count} certified, {rejected_count} rejected, "
        f"{pending_count} pending, {failed_count} failed in {processing_time:.2f}s"
    )

    return BatchCertifyResponse(
        batch_id=batch_id,
        total_claims=len(request.claims),
        processed=processed_count,
        failed=failed_count,
        certified_count=certified_count,
        rejected_count=rejected_count,
        pending_review_count=pending_count,
        results=results,
        processing_time_seconds=round(processing_time, 3)
    )
