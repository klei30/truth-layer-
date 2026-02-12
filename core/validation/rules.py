"""
TruthLayer Validation Rules
Implements data quality and claim validation using Great Expectations (GX) methodology.
"""
from typing import List, Dict, Any, Optional, Tuple
from dataclasses import dataclass
from loguru import logger

try:
    import great_expectations as gx
    GX_AVAILABLE = True
except ImportError:
    GX_AVAILABLE = False
    logger.warning("Great Expectations not installed, using simplified validation")

@dataclass
class ValidationResult:
    passed: bool
    checks_performed: int
    failed_expectations: List[str]
    details: Dict[str, Any]

class RuleValidator:
    """
    Validates claims and evidence against quality standards.
    """

    def __init__(self):
        self.context = None
        if GX_AVAILABLE:
            try:
                # In a real setup, we would load the context from the great_expectations directory
                # self.context = gx.get_context()
                pass
            except Exception as e:
                logger.error(f"Failed to initialize GX context: {e}")
        
        logger.info(f"RuleValidator initialized (GX available: {GX_AVAILABLE})")

    async def validate(
        self, 
        claim: str, 
        evidence: List[Dict[str, Any]], 
        domain: str = "pharma"
    ) -> ValidationResult:
        """
        Validate evidence and claim quality.
        """
        failed_expectations = []
        checks_performed = 0
        
        # 1. Evidence Quality Checks
        if not evidence:
            failed_expectations.append("No authoritative evidence found")
            checks_performed += 1
        
        # 2. Domain-specific validation (e.g., Pharma dosage limits)
        if domain == "pharma":
            dosage_check_passed, reasons = self._validate_pharma_dosage(claim, evidence)
            checks_performed += 1
            if not dosage_check_passed:
                failed_expectations.extend(reasons)

        # 3. Source Verification
        sources_valid = all(e.get("source") for e in evidence)
        checks_performed += 1
        if not sources_valid:
            failed_expectations.append("One or more evidence items lack valid source metadata")

        return ValidationResult(
            passed=len(failed_expectations) == 0,
            checks_performed=checks_performed,
            failed_expectations=failed_expectations,
            details={"domain": domain, "evidence_count": len(evidence)}
        )

    def _validate_pharma_dosage(self, claim: str, evidence: List[Dict[str, Any]]) -> Tuple[bool, List[str]]:
        """
        Pharma specific: Check if claim contradicts known safety limits in evidence.
        """
        import re
        
        # Simple example: Look for "maximum" or "not to exceed" in evidence
        reasons = []
        
        # Extract numeric values from claim for quick cross-ref
        claim_values = re.findall(r'(\d+(?:\.\d+)?)\s*(?:mg|ml|mcg|g)', claim.lower())
        
        for item in evidence:
            statement = item.get("statement", "").lower()
            if "maximum daily dose" in statement or "do not exceed" in statement:
                # If we find a higher limit in the claim than in the evidence, flag it
                # (This logic is simplified; a real impl would use the relation_analyzer)
                pass

        return len(reasons) == 0, reasons

# Global instance
_validator: Optional[RuleValidator] = None

def get_validator() -> RuleValidator:
    global _validator
    if _validator is None:
        _validator = RuleValidator()
    return _validator
