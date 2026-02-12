"""
Pydantic Schemas for API Request/Response Models
"""
from pydantic import BaseModel, Field, ConfigDict
from typing import Optional, List, Dict, Any
from datetime import datetime


class CertifyRequest(BaseModel):
    """Request model for claim certification"""
    claim: str = Field(..., description="The claim to verify", min_length=10, max_length=5000)
    domain: str = Field(default="pharma", description="Domain of the claim (e.g., pharma, legal, financial)")
    context: Optional[Dict[str, Any]] = Field(default=None, description="Additional context for verification")
    priority: Optional[str] = Field(default="normal", description="Priority level: low, normal, high")

    model_config = ConfigDict(
        json_schema_extra={
            "example": {
                "claim": "Ibuprofen maximum daily dose is 3200mg for adults",
                "domain": "pharma",
                "context": {"drug_name": "ibuprofen"},
                "priority": "normal"
            }
        }
    )


class EvidenceItem(BaseModel):
    """Evidence item from authoritative source"""
    fact_id: str
    statement: str
    source: str
    similarity: float = Field(..., description="Similarity score (0-1)")
    drug_name: Optional[str] = None


class CertificationResponse(BaseModel):
    """Response model for certification result"""
    certificate_id: Optional[str] = Field(None, description="Certificate ID if certified")
    review_id: Optional[str] = Field(None, description="Review ID if pending expert review")
    verdict: str = Field(..., description="Verdict: certified, rejected, or pending_review")
    confidence: float = Field(..., description="Overall confidence score (0-1)")
    
    # HalluGraph Metrics
    entity_grounding: Optional[float] = Field(None, description="Entity grounding score (0-1) - % of claim entities found in evidence")
    relation_preservation: Optional[float] = Field(None, description="Relation preservation score (0-1) - % of logical relationships preserved")
    confidence_components: Optional[Dict[str, float]] = Field(None, description="Breakdown of confidence score components")
    
    # Evidence
    evidence: List[EvidenceItem] = Field(default_factory=list, description="Supporting evidence from authoritative sources")
    
    # Routing
    requires_expert: bool = Field(False, description="Whether claim requires expert review")
    risk_level: Optional[str] = Field(None, description="Risk level: low, medium, high")
    
    # Rejection reasons (if applicable)
    rejection_reasons: List[str] = Field(default_factory=list, description="Reasons for rejection")
    
    # Proof
    proof_hash: Optional[str] = Field(None, description="Cryptographic proof hash")
    
    model_config = ConfigDict(
        json_schema_extra={
            "example": {
                "certificate_id": "TL-PHARMA-20240118-ABC123",
                "verdict": "certified",
                "confidence": 0.95,
                "entity_grounding": 0.98,
                "relation_preservation": 0.96,
                "evidence": [
                    {
                        "fact_id": "FDA-DOSAGE-12345678",
                        "statement": "The maximum daily dose of ibuprofen for adults is 3200mg",
                        "source": "openFDA/drug/label",
                        "similarity": 0.97,
                        "drug_name": "ibuprofen"
                    }
                ],
                "requires_expert": False,
                "risk_level": "low",
                "rejection_reasons": [],
                "proof_hash": "a1b2c3d4e5f6..."
            }
        }
    )


class CertificateDetail(BaseModel):
    """Detailed certificate information"""
    certificate_id: str = Field(..., alias="id")  # Map 'id' from DB to 'certificate_id'
    claim_text: str
    verdict: str
    confidence_score: Optional[float] = None
    entity_grounding: Optional[float] = None
    relation_preservation: Optional[float] = None
    evidence: Optional[Dict[str, Any]] = None
    proof_hash: Optional[str] = None
    expert_reviewed: bool = False
    expert_verdict: Optional[str] = None
    risk_level: Optional[str] = None
    domain: str
    issued_at: datetime
    expires_at: datetime

    model_config = ConfigDict(from_attributes=True, populate_by_name=True)



class ProofDetail(BaseModel):
    """Proof verification details"""
    certificate_id: str
    proof_hash: str
    is_valid: bool
    issued_at: datetime
    expires_at: datetime
    verification_timestamp: datetime

    model_config = ConfigDict(
        json_schema_extra={
            "example": {
                "certificate_id": "TL-PHARMA-20240118-ABC123",
                "proof_hash": "a1b2c3d4e5f6...",
                "is_valid": True,
                "issued_at": "2024-01-18T10:00:00Z",
                "expires_at": "2025-01-18T10:00:00Z",
                "verification_timestamp": "2024-01-18T15:30:00Z"
            }
        }
    )


class HealthCheckResponse(BaseModel):
    """Health check response"""
    status: str = Field(..., description="Service status")
    version: str = Field(..., description="API version")
    database: str = Field(..., description="Database connection status")
    timestamp: datetime = Field(default_factory=datetime.utcnow)


# ============================================================================
# Batch Certification Schemas
# ============================================================================

class BatchClaimItem(BaseModel):
    """Single claim item for batch certification"""
    claim: str = Field(..., description="The claim to verify", min_length=10, max_length=5000)
    claim_id: Optional[str] = Field(None, description="Optional client-provided claim identifier")
    context: Optional[Dict[str, Any]] = Field(default=None, description="Additional context for this claim")


class BatchCertifyRequest(BaseModel):
    """Request model for batch certification"""
    claims: List[BatchClaimItem] = Field(
        ...,
        description="List of claims to certify",
        min_length=1,
        max_length=100
    )
    domain: str = Field(default="pharma", description="Domain for all claims")
    priority: Optional[str] = Field(default="normal", description="Priority level: low, normal, high")

    model_config = ConfigDict(
        json_schema_extra={
            "example": {
                "claims": [
                    {"claim": "Ibuprofen maximum daily dose is 3200mg for adults", "claim_id": "claim-001"},
                    {"claim": "Acetaminophen can temporarily relieve minor aches and pains.", "claim_id": "claim-002"}
                ],
                "domain": "pharma",
                "priority": "normal"
            }
        }
    )


class BatchCertificationResult(BaseModel):
    """Result for a single claim in batch"""
    claim_id: Optional[str] = Field(None, description="Client-provided claim identifier")
    index: int = Field(..., description="Index of claim in original request")
    claim: str = Field(..., description="The original claim text")
    certificate_id: Optional[str] = None
    review_id: Optional[str] = None
    verdict: str = Field(..., description="Verdict: certified, rejected, pending_review, or error")
    confidence: Optional[float] = None
    entity_grounding: Optional[float] = None
    relation_preservation: Optional[float] = None
    risk_level: Optional[str] = None
    error: Optional[str] = Field(None, description="Error message if processing failed")


class BatchCertifyResponse(BaseModel):
    """Response model for batch certification"""
    batch_id: str = Field(..., description="Unique batch identifier")
    total_claims: int = Field(..., description="Total number of claims submitted")
    processed: int = Field(..., description="Number of claims successfully processed")
    failed: int = Field(..., description="Number of claims that failed processing")

    # Summary statistics
    certified_count: int = Field(0, description="Number of claims certified")
    rejected_count: int = Field(0, description="Number of claims rejected")
    pending_review_count: int = Field(0, description="Number of claims pending review")

    # Individual results
    results: List[BatchCertificationResult] = Field(..., description="Results for each claim")

    # Timing
    processing_time_seconds: float = Field(..., description="Total processing time in seconds")

    model_config = ConfigDict(
        json_schema_extra={
            "example": {
                "batch_id": "BATCH-20240118-ABC123",
                "total_claims": 10,
                "processed": 10,
                "failed": 0,
                "certified_count": 7,
                "rejected_count": 1,
                "pending_review_count": 2,
                "results": [],
                "processing_time_seconds": 15.5
            }
        }
    )
