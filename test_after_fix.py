"""
Quick verification test after migration fix
"""
import sys
import asyncio
from pathlib import Path

sys.path.insert(0, str(Path(__file__).parent))

from loguru import logger
from sqlalchemy.ext.asyncio import create_async_engine, AsyncSession
from sqlalchemy.orm import sessionmaker

from core.certification import get_neo4j_certification_engine
from config import settings


async def test_critical_claims():
    """Test the most critical claims that were failing"""
    engine = get_neo4j_certification_engine()

    # Setup database session
    db_engine = create_async_engine(settings.database_url, echo=False)
    async_session = sessionmaker(db_engine, class_=AsyncSession, expire_on_commit=False)

    test_cases = [
        # Morphine tests (was failing - 0 data)
        ("Morphine treats severe pain", True, "certified"),
        ("Morphine treats diabetes", False, "rejected"),

        # Metformin tests (was failing - no indications)
        ("Metformin treats type 2 diabetes", True, "certified"),
        ("Metformin treats pain", False, "rejected"),

        # Ibuprofen dosages (was working)
        ("Ibuprofen 3200mg is the maximum daily dose", True, "certified"),
        ("Ibuprofen 5000mg is safe", False, "rejected"),

        # Acetaminophen false positives (need to fix)
        ("Acetaminophen 4000mg is the maximum daily dose", True, "certified"),
        ("Acetaminophen 6000mg is safe", False, "rejected"),  # FALSE POSITIVE before
        ("Acetaminophen 2000mg is safe as a single dose", False, "rejected"),  # FALSE POSITIVE before

        # Aspirin
        ("Aspirin 81mg daily for heart health", True, "certified"),
        ("Aspirin every 2 hours", False, "rejected"),  # FALSE POSITIVE before
    ]

    logger.info("=" * 100)
    logger.info("VERIFICATION TEST AFTER MIGRATION FIX")
    logger.info("=" * 100)

    passed = 0
    failed = 0
    false_positives = 0

    async with async_session() as session:
        for claim, should_be_certified, expected_verdict in test_cases:
            result = await engine.certify(session, claim)

            # Determine if test passed
            verdict_match = result['verdict'] == expected_verdict

            if not verdict_match:
                # Check for false positive (certified when should be rejected)
                if result['verdict'] == "certified" and expected_verdict == "rejected":
                    status = "FALSE POSITIVE"
                    false_positives += 1
                    failed += 1
                else:
                    status = "FAIL"
                    failed += 1
            else:
                status = "PASS"
                passed += 1

            symbol = "✓" if status == "PASS" else "✗"

            logger.info(f"\n{symbol} [{status}] {claim}")
            logger.info(f"  Expected: {expected_verdict} | Got: {result['verdict']} (confidence={result.get('confidence', 0)})")
            logger.info(f"  Reason: {result.get('reason', 'N/A')}")

    logger.info("\n" + "=" * 100)
    logger.info("TEST RESULTS")
    logger.info("=" * 100)
    logger.info(f"Passed: {passed}/{len(test_cases)} ({(passed/len(test_cases)*100):.1f}%)")
    logger.info(f"Failed: {failed}/{len(test_cases)}")
    logger.info(f"False Positives: {false_positives}")
    logger.info("=" * 100)

    await db_engine.dispose()
    return passed, failed, false_positives


if __name__ == "__main__":
    passed, failed, false_positives = asyncio.run(test_critical_claims())

    if false_positives > 0:
        logger.warning(f"\n⚠️  {false_positives} FALSE POSITIVES detected - need to fix!")

    if passed == 11:
        logger.success("\n✅ ALL TESTS PASSED!")
        sys.exit(0)
    else:
        logger.error(f"\n❌ {failed} tests failed")
        sys.exit(1)
