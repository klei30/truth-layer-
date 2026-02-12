"""
API Endpoint: GET /v1/proofs/{id}
Verify cryptographic proofs
"""
from fastapi import APIRouter, Depends, HTTPException
from sqlalchemy.ext.asyncio import AsyncSession
from sqlalchemy import select
from loguru import logger
from datetime import datetime

from api.schemas import ProofDetail
from db import get_db
from db.models import Certificate
from core.certification import ProofGenerator

router = APIRouter(prefix="/v1", tags=["proofs"])


@router.get("/proofs/{certificate_id}", response_model=ProofDetail)
async def verify_proof(
    certificate_id: str,
    db: AsyncSession = Depends(get_db)
):
    """
    Verify the cryptographic proof of a certificate.
    
    This endpoint:
    1. Retrieves the certificate
    2. Recomputes the proof hash from certificate data
    3. Compares with stored proof hash
    4. Returns verification result
    
    This allows anyone to independently verify certificate integrity.
    """
    try:
        logger.info(f"Verifying proof for certificate: {certificate_id}")
        
        # Query certificate
        stmt = select(Certificate).where(Certificate.id == certificate_id)
        result = await db.execute(stmt)
        certificate = result.scalar_one_or_none()
        
        if not certificate:
            logger.warning(f"Certificate not found: {certificate_id}")
            raise HTTPException(status_code=404, detail="Certificate not found")
        
        # Verify proof
        proof_gen = ProofGenerator()
        
        # Prepare certificate data for verification - MUST match create_certificate_data structure
        # Get facts_used from evidence
        facts_used = []
        if certificate.evidence and "items" in certificate.evidence:
            facts_used = sorted([e.get("fact_id") for e in certificate.evidence["items"] if e.get("fact_id")])
        
        cert_data = {
            "certificate_id": certificate.id,
            "claim_hash": certificate.claim_hash,
            "verdict": certificate.verdict,
            "domain": certificate.domain,
            "facts_used": facts_used,
            "evidence_count": len(certificate.evidence.get("items", [])) if certificate.evidence else 0,
            "entity_grounding": round(certificate.entity_grounding, 4) if certificate.entity_grounding is not None else None,
            "relation_preservation": round(certificate.relation_preservation, 4) if certificate.relation_preservation is not None else None,
            "confidence": round(certificate.confidence_score, 4) if certificate.confidence_score is not None else None,  # Note: 'confidence' not 'confidence_score'
            "expert_verdict": {"verdict": certificate.expert_verdict} if certificate.expert_verdict else None,
            "risk_level": certificate.risk_level,
            "issued_at": certificate.issued_at.isoformat(),
            "expires_at": certificate.expires_at.isoformat()
        }
        
        is_valid = proof_gen.verify_proof(cert_data, certificate.proof_hash)
        
        # Check expiration
        is_expired = certificate.expires_at < datetime.utcnow()
        final_validity = is_valid and not is_expired
        
        logger.info(f"Proof verification result: {final_validity}")
        
        return ProofDetail(
            certificate_id=certificate_id,
            proof_hash=certificate.proof_hash,
            is_valid=final_validity,
            issued_at=certificate.issued_at,
            expires_at=certificate.expires_at,
            verification_timestamp=datetime.utcnow()
        )
        
    except HTTPException:
        raise
    except Exception as e:
        logger.error(f"Proof verification failed: {str(e)}")
        raise HTTPException(status_code=500, detail=f"Proof verification failed: {str(e)}")
