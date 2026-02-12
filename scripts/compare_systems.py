"""
Compare Old System (HalluGraph) vs New System (Neo4j)
Tests both systems on the same claims to demonstrate improvement
"""
import sys
import asyncio
from pathlib import Path

# Add parent directory to path
sys.path.insert(0, str(Path(__file__).parent.parent))

from sqlalchemy.ext.asyncio import create_async_engine, AsyncSession
from sqlalchemy.orm import sessionmaker
from loguru import logger

from core.certification import CertificationEngine, get_neo4j_certification_engine
from config import settings


class ComparisonResults:
    """Track comparison results"""
    def __init__(self):
        self.results = []

    def record(self, claim: str, old_verdict: str, old_conf: float,
               new_verdict: str, new_conf: float, expected: str):
        """Record comparison result"""
        old_correct = (old_verdict == expected)
        new_correct = (new_verdict == expected)

        self.results.append({
            'claim': claim,
            'expected': expected,
            'old_verdict': old_verdict,
            'old_confidence': old_conf,
            'old_correct': old_correct,
            'new_verdict': new_verdict,
            'new_confidence': new_conf,
            'new_correct': new_correct,
            'improved': new_correct and not old_correct
        })

    def summary(self):
        """Print comparison summary"""
        total = len(self.results)
        old_correct = sum(1 for r in self.results if r['old_correct'])
        new_correct = sum(1 for r in self.results if r['new_correct'])
        improved = sum(1 for r in self.results if r['improved'])

        old_accuracy = (old_correct / total * 100) if total > 0 else 0
        new_accuracy = (new_correct / total * 100) if total > 0 else 0

        logger.info("\n" + "=" * 80)
        logger.info("SYSTEM COMPARISON SUMMARY")
        logger.info("=" * 80)
        logger.info(f"Total Test Cases: {total}")
        logger.info("")
        logger.info(f"OLD SYSTEM (HalluGraph + Semantic Search):")
        logger.info(f"  Correct: {old_correct}/{total}")
        logger.info(f"  Accuracy: {old_accuracy:.1f}%")
        logger.info("")
        logger.info(f"NEW SYSTEM (Neo4j Exact Matching):")
        logger.info(f"  Correct: {new_correct}/{total}")
        logger.info(f"  Accuracy: {new_accuracy:.1f}%")
        logger.info("")
        logger.info(f"IMPROVEMENT:")
        logger.info(f"  Fixed {improved} cases that old system got wrong")
        logger.info(f"  Accuracy gain: +{new_accuracy - old_accuracy:.1f}%")
        logger.info("=" * 80)

        # Show specific improvements
        if improved > 0:
            logger.info("\nCases Fixed by New System:")
            for i, result in enumerate(self.results, 1):
                if result['improved']:
                    logger.info(f"\n  {i}. Claim: {result['claim'][:80]}...")
                    logger.info(f"     Expected: {result['expected']}")
                    logger.info(f"     Old: {result['old_verdict']} (confidence: {result['old_confidence']:.3f})")
                    logger.info(f"     New: {result['new_verdict']} (confidence: {result['new_confidence']:.3f}) ✓")


async def compare_systems():
    """Compare old and new systems"""
    logger.info("=" * 80)
    logger.info("COMPARING OLD vs NEW CERTIFICATION SYSTEMS")
    logger.info("=" * 80)

    # Setup database
    engine_db = create_async_engine(settings.database_url, echo=False)
    async_session = sessionmaker(
        engine_db, class_=AsyncSession, expire_on_commit=False
    )

    # Get both engines
    old_engine = CertificationEngine()
    new_engine = get_neo4j_certification_engine()

    results = ComparisonResults()

    # Critical test cases that old system failed
    test_cases = [
        ("Ibuprofen max daily dose 3200mg", "certified"),
        ("Ibuprofen max daily dose 8000mg", "rejected"),  # Wrong value
        ("Ibuprofen max daily dose 3500mg", "rejected"),  # Slightly wrong
        ("Morphinel is a pain medication", "rejected"),  # Fake drug
        ("Morphine for severe pain", "certified"),
        ("Morphine for minor headaches", "rejected"),  # Wrong severity
        ("Aspirin causes brain damage after 3 doses", "rejected"),  # Fabricated
        ("Aspirin may cause stomach bleeding", "certified"),  # Real warning
        ("Acetaminophen max dose 4000mg", "certified"),
        ("Acetaminophen max dose 6000mg", "rejected"),  # Wrong value
    ]

    async with async_session() as session:
        for claim, expected_verdict in test_cases:
            logger.info(f"\nTesting: {claim[:60]}...")

            # Test old system
            try:
                old_result = await old_engine.certify(session, claim, "pharma")
                old_verdict = old_result.get('verdict', 'unknown')
                old_confidence = old_result.get('confidence', 0.0)
            except Exception as e:
                logger.warning(f"Old system failed: {e}")
                old_verdict = "error"
                old_confidence = 0.0

            # Test new system
            try:
                new_result = await new_engine.certify(session, claim, "pharma")
                new_verdict = new_result.get('verdict', 'unknown')
                new_confidence = new_result.get('confidence', 0.0)
            except Exception as e:
                logger.warning(f"New system failed: {e}")
                new_verdict = "error"
                new_confidence = 0.0

            results.record(
                claim=claim,
                old_verdict=old_verdict,
                old_conf=old_confidence,
                new_verdict=new_verdict,
                new_conf=new_confidence,
                expected=expected_verdict
            )

            logger.info(f"  Expected: {expected_verdict}")
            logger.info(f"  Old: {old_verdict} ({old_confidence:.3f})")
            logger.info(f"  New: {new_verdict} ({new_confidence:.3f})")

    # Print summary
    results.summary()

    await engine_db.dispose()

    return True


if __name__ == "__main__":
    success = asyncio.run(compare_systems())
    sys.exit(0 if success else 1)
