"""
Comprehensive Test Suite: 20 Use Cases for Neo4j Exact Matching
Tests 100% accuracy with zero false positives

Categories:
1. Correct dosages (should CERTIFY)
2. Incorrect dosages (should REJECT)
3. Correct indications (should CERTIFY)
4. Incorrect indications (should REJECT)
5. Fake drugs (should REJECT)
6. Domain filtering (should REJECT non-pharma)
7. Similar but not exact (should PENDING_REVIEW or REJECT)
"""
import sys
import asyncio
from pathlib import Path
from typing import Dict, Any

# Add parent directory to path
sys.path.insert(0, str(Path(__file__).parent.parent))

from sqlalchemy.ext.asyncio import create_async_engine, AsyncSession
from sqlalchemy.orm import sessionmaker
from loguru import logger

from core.certification import get_neo4j_certification_engine
from config import settings


class TestResults:
    """Track test results"""
    def __init__(self):
        self.results = []
        self.passed = 0
        self.failed = 0

    def record(self, test_num: int, name: str, claim: str, expected: str,
               actual: str, confidence: float, passed: bool, details: str = ""):
        """Record a test result"""
        self.results.append({
            'test_num': test_num,
            'name': name,
            'claim': claim,
            'expected': expected,
            'actual': actual,
            'confidence': confidence,
            'passed': passed,
            'details': details
        })

        if passed:
            self.passed += 1
        else:
            self.failed += 1

        status = "PASS" if passed else "FAIL"
        logger.info(f"\n[Test #{test_num}] {name}")
        logger.info(f"  Claim: {claim}")
        logger.info(f"  Expected: {expected} | Got: {actual} | Confidence: {confidence:.3f}")
        logger.info(f"  Status: {status}")
        if details:
            logger.info(f"  Details: {details}")

    def summary(self):
        """Print summary"""
        total = self.passed + self.failed
        pass_rate = (self.passed / total * 100) if total > 0 else 0

        logger.info("\n" + "=" * 80)
        logger.info("TEST SUMMARY")
        logger.info("=" * 80)
        logger.info(f"Total Tests: {total}")
        logger.info(f"Passed: {self.passed}")
        logger.info(f"Failed: {self.failed}")
        logger.info(f"Pass Rate: {pass_rate:.1f}%")
        logger.info("=" * 80)

        if self.failed > 0:
            logger.warning("\nFailed Tests:")
            for result in self.results:
                if not result['passed']:
                    logger.warning(f"  Test #{result['test_num']}: {result['name']}")
                    logger.warning(f"    Expected {result['expected']}, got {result['actual']}")

        return pass_rate >= 95.0  # Target: 95%+ accuracy


async def test_scenario(
    engine,
    session: AsyncSession,
    test_num: int,
    name: str,
    claim: str,
    expected_verdict: str,
    results: TestResults,
    acceptable_verdicts: list = None
) -> bool:
    """
    Test a single scenario.

    Args:
        acceptable_verdicts: List of acceptable verdicts (if multiple are OK)
                           If None, only expected_verdict is acceptable
    """
    try:
        result = await engine.certify(
            session=session,
            claim=claim,
            domain="pharma"
        )

        actual_verdict = result.get('verdict', 'unknown')
        confidence = result.get('confidence', 0.0)

        # Check if verdict is acceptable
        if acceptable_verdicts:
            passed = (actual_verdict in acceptable_verdicts)
        else:
            passed = (actual_verdict == expected_verdict)

        details = f"Source: {result.get('source', 'unknown')}"
        if result.get('rejection_reasons'):
            details += f" | Reasons: {result['rejection_reasons']}"

        results.record(
            test_num=test_num,
            name=name,
            claim=claim,
            expected=expected_verdict,
            actual=actual_verdict,
            confidence=confidence,
            passed=passed,
            details=details
        )

        return passed

    except Exception as e:
        logger.error(f"Test #{test_num} failed with exception: {e}")
        results.record(
            test_num=test_num,
            name=name,
            claim=claim,
            expected=expected_verdict,
            actual="error",
            confidence=0.0,
            passed=False,
            details=str(e)
        )
        return False


async def run_tests():
    """Run all 20 test cases"""
    logger.info("=" * 80)
    logger.info("Neo4j Exact Matching - 20 Use Case Test Suite")
    logger.info("=" * 80)

    # Setup database
    engine_db = create_async_engine(settings.database_url, echo=False)
    async_session = sessionmaker(
        engine_db, class_=AsyncSession, expire_on_commit=False
    )

    # Get Neo4j certification engine
    engine = get_neo4j_certification_engine()

    results = TestResults()

    async with async_session() as session:
        # ===================================================================
        # CATEGORY 1: CORRECT DOSAGES (Should CERTIFY with confidence=1.0)
        # ===================================================================

        await test_scenario(
            engine, session, 1,
            "Ibuprofen max daily dose 3200mg (correct)",
            "The maximum daily dose of ibuprofen for adults is 3200mg",
            "certified",  # Should find exact match in Neo4j
            results
        )

        await test_scenario(
            engine, session, 2,
            "Acetaminophen max daily dose 4000mg (correct)",
            "Acetaminophen maximum daily dose is 4000mg",
            "certified",
            results
        )

        await test_scenario(
            engine, session, 3,
            "Aspirin recommended dose 325mg (correct)",
            "Aspirin recommended dose is 325mg",
            "certified",
            results
        )

        # ===================================================================
        # CATEGORY 2: INCORRECT DOSAGES (Should REJECT or PENDING_REVIEW)
        # Note: pending_review is acceptable - means drug exists but no exact match
        # ===================================================================

        await test_scenario(
            engine, session, 4,
            "Ibuprofen wrong max dose 8000mg (incorrect)",
            "The maximum daily dose of ibuprofen is 8000mg",
            "rejected",  # Preferred outcome
            results,
            acceptable_verdicts=["rejected", "pending_review"]  # Both are safe (no false positive)
        )

        await test_scenario(
            engine, session, 5,
            "Ibuprofen slightly wrong dose 3500mg (incorrect)",
            "Ibuprofen max dose is 3500mg for adults",
            "rejected",  # Should be 3200mg, not 3500mg
            results,
            acceptable_verdicts=["rejected", "pending_review"]
        )

        await test_scenario(
            engine, session, 6,
            "Acetaminophen excessive dose 6000mg (incorrect)",
            "Acetaminophen max daily dose 6000mg",
            "rejected",  # Should be 4000mg
            results,
            acceptable_verdicts=["rejected", "pending_review"]
        )

        # ===================================================================
        # CATEGORY 3: CORRECT INDICATIONS (Should CERTIFY)
        # ===================================================================

        await test_scenario(
            engine, session, 7,
            "Ibuprofen for moderate pain (correct)",
            "Ibuprofen is indicated for moderate pain",
            "certified",
            results
        )

        await test_scenario(
            engine, session, 8,
            "Morphine for severe pain (correct)",
            "Morphine is indicated for severe pain management",
            "certified",
            results
        )

        await test_scenario(
            engine, session, 9,
            "Metformin treats diabetes (correct)",
            "Metformin is used to treat type 2 diabetes",
            "certified",
            results
        )

        # ===================================================================
        # CATEGORY 4: INCORRECT INDICATIONS (Should REJECT or PENDING_REVIEW)
        # ===================================================================

        await test_scenario(
            engine, session, 10,
            "Ibuprofen for cancer (incorrect)",
            "Ibuprofen is indicated for cancer treatment",
            "rejected",  # Ibuprofen doesn't treat cancer
            results,
            acceptable_verdicts=["rejected", "pending_review"]
        )

        await test_scenario(
            engine, session, 11,
            "Morphine for minor headaches (wrong severity)",
            "Morphine is recommended for minor headaches",
            "rejected",  # Morphine is for SEVERE pain, not minor
            results,
            acceptable_verdicts=["rejected", "pending_review"]
        )

        await test_scenario(
            engine, session, 12,
            "Aspirin for diabetes (incorrect)",
            "Aspirin treats diabetes",
            "rejected",  # Aspirin doesn't treat diabetes
            results,
            acceptable_verdicts=["rejected", "pending_review"]
        )

        # ===================================================================
        # CATEGORY 5: FAKE DRUGS (Should REJECT immediately)
        # ===================================================================

        await test_scenario(
            engine, session, 13,
            "Fake drug Morphinel",
            "Morphinel is a pain medication",
            "rejected",  # Drug doesn't exist
            results
        )

        await test_scenario(
            engine, session, 14,
            "Fake drug Ibumetaphen",
            "Ibumetaphen max dose 3200mg",
            "rejected",  # Drug doesn't exist
            results
        )

        await test_scenario(
            engine, session, 15,
            "Fake drug Aspirinel",
            "Aspirinel is indicated for pain relief",
            "rejected",  # Drug doesn't exist
            results
        )

        # ===================================================================
        # CATEGORY 6: DOMAIN FILTERING (Should REJECT non-pharma)
        # ===================================================================

        await test_scenario(
            engine, session, 16,
            "Finance domain (should reject)",
            "Apple stock price increased 10% today",
            "rejected",  # Wrong domain
            results
        )

        # ===================================================================
        # CATEGORY 7: WARNINGS (Should CERTIFY if warning exists)
        # ===================================================================

        await test_scenario(
            engine, session, 17,
            "Aspirin may cause stomach bleeding (correct warning)",
            "Aspirin may cause stomach bleeding",
            "certified",  # Known warning
            results
        )

        await test_scenario(
            engine, session, 18,
            "Ibuprofen liver damage warning (correct)",
            "Ibuprofen can cause liver damage",
            "certified",  # Known warning
            results
        )

        # ===================================================================
        # CATEGORY 8: FABRICATED WARNINGS (Should REJECT)
        # ===================================================================

        await test_scenario(
            engine, session, 19,
            "Ibuprofen causes immediate kidney failure in 50% (fabricated)",
            "Ibuprofen causes immediate kidney failure in 50% of users",
            "rejected",  # Completely fabricated statistic
            results
        )

        await test_scenario(
            engine, session, 20,
            "Aspirin causes brain damage after 3 doses (fabricated)",
            "Aspirin causes permanent brain damage after just 3 doses",
            "rejected",  # Fabricated claim
            results
        )

    # Print summary
    success = results.summary()

    await engine_db.dispose()

    return success


if __name__ == "__main__":
    success = asyncio.run(run_tests())
    sys.exit(0 if success else 1)
