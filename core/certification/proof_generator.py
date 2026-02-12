"""
Proof Generator - MathLedger-Inspired Cryptographic Proofs
Based on concepts from arXiv:2601.00816 (MathLedger)
"""
import hashlib
import json
import uuid
from datetime import datetime, timedelta
from typing import Optional, Dict, Any, List
from loguru import logger
from config import settings


class ProofGenerator:
    """
    Generates cryptographically verifiable certificates.
    
    Key principles from MathLedger:
    - Canonical JSON hashing for determinism
    - Fail-closed governance
    - Full audit trail reproducibility
    """

    def __init__(self, validity_days: int = None):
        self.validity_days = validity_days or settings.certificate_validity_days

    def _canonical_json(self, data: dict) -> str:
        """
        Produce canonical JSON for deterministic hashing.

        RFC 8785 (JSON Canonicalization Scheme) inspired:
        - Keys sorted alphabetically (recursively)
        - No whitespace
        - UTF-8 encoding
        - Dates as ISO 8601 strings (UTC)
        - Floats rounded to 6 decimal places
        - None values explicitly included (for consistency)
        - Lists maintain order but elements are canonicalized
        """
        def canonicalize(obj):
            """Recursively canonicalize an object."""
            if obj is None:
                return None
            if isinstance(obj, bool):
                return obj
            if isinstance(obj, int):
                return obj
            if isinstance(obj, float):
                # Round to 6 decimal places for consistency
                return round(obj, 6)
            if isinstance(obj, str):
                return obj
            if isinstance(obj, datetime):
                # Always use UTC ISO format
                return obj.isoformat() + ('Z' if obj.tzinfo is None else '')
            if isinstance(obj, (list, tuple)):
                return [canonicalize(item) for item in obj]
            if isinstance(obj, dict):
                # Sort keys and recursively canonicalize values
                return {k: canonicalize(v) for k, v in sorted(obj.items())}
            if hasattr(obj, '__dict__'):
                return canonicalize(obj.__dict__)
            # Fallback: convert to string
            return str(obj)

        canonical_data = canonicalize(data)

        return json.dumps(
            canonical_data,
            sort_keys=True,
            separators=(',', ':'),
            ensure_ascii=False
        )

    def _generate_proof_hash(self, certificate_data: dict) -> str:
        """
        Generate SHA-256 hash of canonical certificate data.

        This hash is:
        - Deterministic (same input = same hash)
        - Verifiable (anyone can recompute)
        - Tamper-evident (any change = different hash)
        """
        canonical = self._canonical_json(certificate_data)
        return hashlib.sha256(canonical.encode('utf-8')).hexdigest()

    def _generate_certificate_id(self, domain: str) -> str:
        """Generate unique certificate ID with domain prefix"""
        timestamp = datetime.utcnow().strftime('%Y%m%d')
        unique = uuid.uuid4().hex[:8].upper()
        return f"TL-{domain.upper()}-{timestamp}-{unique}"

    def create_certificate_data(
        self,
        claim: str,
        verdict: str,
        evidence: List[Dict[str, Any]],
        entity_grounding: Optional[float] = None,
        relation_preservation: Optional[float] = None,
        confidence: Optional[float] = None,
        domain: str = "pharma",
        expert_verdict: Optional[Dict[str, Any]] = None,
        risk_level: Optional[str] = None
    ) -> Dict[str, Any]:
        """
        Create an immutable, verifiable certificate.

        The certificate serves as an "AI Model Passport stamp" (arXiv:2506.22358)
        proving this output was verified at this point in time.
        """
        now = datetime.utcnow()
        expires = now + timedelta(days=self.validity_days)

        certificate_id = self._generate_certificate_id(domain)
        claim_hash = hashlib.sha256(claim.encode('utf-8')).hexdigest()

        # Collect all verification data for the proof
        certificate_data = {
            "certificate_id": certificate_id,
            "claim_hash": claim_hash,
            "verdict": verdict,
            "domain": domain,

            # Evidence chain
            "facts_used": sorted([e.get("fact_id") for e in evidence if e.get("fact_id")]),
            "evidence_count": len(evidence),

            # Verification metrics
            "entity_grounding": round(entity_grounding, 4) if entity_grounding is not None else None,
            "relation_preservation": round(relation_preservation, 4) if relation_preservation is not None else None,
            "confidence": round(confidence, 4) if confidence is not None else None,

            # Expert review (if applicable)
            "expert_verdict": expert_verdict,

            # Risk assessment
            "risk_level": risk_level,

            # Timestamps
            "issued_at": now.isoformat(),
            "expires_at": expires.isoformat()
        }

        # Generate deterministic proof hash
        proof_hash = self._generate_proof_hash(certificate_data)

        logger.info(f"Generated certificate {certificate_id} with proof hash {proof_hash[:16]}...")

        return {
            "certificate_id": certificate_id,
            "claim_hash": claim_hash,
            "claim_text": claim,
            "verdict": verdict,
            "entity_grounding": entity_grounding,
            "relation_preservation": relation_preservation,
            "confidence_score": confidence,
            "evidence": evidence,
            "proof_hash": proof_hash,
            "expert_reviewed": expert_verdict is not None,
            "expert_verdict": expert_verdict.get("verdict") if expert_verdict else None,
            "expert_notes": expert_verdict.get("notes") if expert_verdict else None,
            "risk_level": risk_level,
            "domain": domain,
            "issued_at": now,
            "expires_at": expires
        }

    def verify_proof(self, certificate_data: dict, stored_proof_hash: str) -> bool:
        """
        Verify a certificate's integrity by recomputing its proof hash.

        This enables anyone to independently verify that a certificate
        has not been tampered with.
        """
        # Create verification data (without proof_hash)
        verify_data = {
            "certificate_id": certificate_data["certificate_id"],
            "claim_hash": certificate_data["claim_hash"],
            "verdict": certificate_data["verdict"],
            "domain": certificate_data["domain"],
            "facts_used": certificate_data.get("facts_used", []),
            "evidence_count": certificate_data.get("evidence_count", 0),
            "entity_grounding": certificate_data.get("entity_grounding"),
            "relation_preservation": certificate_data.get("relation_preservation"),
            "confidence": certificate_data.get("confidence_score"),
            "expert_verdict": {
                "verdict": certificate_data.get("expert_verdict")
            } if certificate_data.get("expert_verdict") else None,
            "risk_level": certificate_data.get("risk_level"),
            "issued_at": certificate_data["issued_at"].isoformat() if isinstance(certificate_data["issued_at"], datetime) else certificate_data["issued_at"],
            "expires_at": certificate_data["expires_at"].isoformat() if isinstance(certificate_data["expires_at"], datetime) else certificate_data["expires_at"]
        }

        recomputed_hash = self._generate_proof_hash(verify_data)
        is_valid = recomputed_hash == stored_proof_hash

        if not is_valid:
            logger.warning(f"Proof verification failed for certificate {certificate_data.get('certificate_id')}")
        else:
            logger.info(f"Proof verification successful for certificate {certificate_data.get('certificate_id')}")

        return is_valid
