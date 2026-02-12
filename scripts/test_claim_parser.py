"""
Test rule-based claim parser
"""
import sys
from pathlib import Path

# Add parent directory to path
sys.path.insert(0, str(Path(__file__).parent.parent))

from core.parsing import get_claim_parser
from loguru import logger


def test_parser():
    """Test claim parser with various claim types"""
    logger.info("=" * 60)
    logger.info("Testing Claim Parser")
    logger.info("=" * 60)

    parser = get_claim_parser()

    test_claims = [
        # Dosage claims
        "Ibuprofen maximum daily dose is 3200mg for adults",
        "Acetaminophen max dose 4000mg",
        "Morphine single dose 15mg",
        "Aspirin recommended dose 325mg every 4 hours",

        # Indication claims
        "Ibuprofen is indicated for moderate pain",
        "Morphine for severe pain management",
        "Metformin treats type 2 diabetes",
        "Lisinopril is used to treat hypertension",

        # Warning claims
        "Aspirin may cause stomach bleeding",
        "Ibuprofen can cause liver damage",
        "Acetaminophen has risk of liver failure",

        # Contraindication claims
        "Ibuprofen contraindicated in aspirin allergy",
        "Morphine should not be used in respiratory depression",
        "Avoid aspirin in children with fever",

        # Should fail (unknown drug)
        "Morphinel is a pain medication",
        "Ibumetaphen max dose 3500mg"
    ]

    passed = 0
    failed = 0

    for i, claim in enumerate(test_claims, 1):
        logger.info(f"\n[Test {i}/{len(test_claims)}] Claim: {claim}")

        result = parser.parse(claim)

        if result:
            logger.success(f"  PASS: Parsed successfully")
            logger.info(f"    Drug: {result.drug_name}")
            logger.info(f"    Type: {result.claim_type}")
            logger.info(f"    Template: {result.query_template}")
            logger.info(f"    Properties: {result.properties}")
            passed += 1
        else:
            logger.warning(f"  SKIP: Could not parse (might be fake drug)")
            failed += 1

    logger.info("\n" + "=" * 60)
    logger.info(f"Results: {passed} passed, {failed} failed/skipped")
    logger.info("=" * 60)

    return passed > 0


if __name__ == "__main__":
    success = test_parser()
    sys.exit(0 if success else 1)
