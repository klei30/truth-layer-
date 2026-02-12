"""
Priority 1 Test: Correct Dosages (50 tests)
Quick test to measure improvement after Priority 1 fixes
"""
import sys
import asyncio
from pathlib import Path

sys.path.insert(0, str(Path(__file__).parent.parent))

from sqlalchemy.ext.asyncio import create_async_engine, AsyncSession
from sqlalchemy.orm import sessionmaker
from loguru import logger

from core.certification import get_neo4j_certification_engine
from config import settings


async def test_priority1_dosages():
    """Test the 50 correct dosages from Priority 1"""
    logger.info("=" * 100)
    logger.info("PRIORITY 1: CORRECT DOSAGES TEST (50 cases)")
    logger.info("=" * 100)

    # Setup database
    engine_db = create_async_engine(settings.database_url, echo=False)
    async_session = sessionmaker(
        engine_db, class_=AsyncSession, expire_on_commit=False
    )

    # Get Neo4j certification engine
    engine = get_neo4j_certification_engine()

    correct_dosages = [
        ("Ibuprofen max daily dose 3200mg", "The maximum daily dose of ibuprofen is 3200mg"),
        ("Ibuprofen standard dose 200mg", "Ibuprofen standard dose is 200mg"),
        ("Ibuprofen max single dose 800mg", "Ibuprofen maximum single dose is 800mg"),
        ("Acetaminophen max daily 4000mg", "Acetaminophen maximum daily dose is 4000mg"),
        ("Acetaminophen standard 500mg", "Acetaminophen standard dose is 500mg"),
        ("Acetaminophen max single 1000mg", "Acetaminophen max single dose is 1000mg"),
        ("Aspirin low dose 81mg", "Aspirin low dose is 81mg"),
        ("Aspirin standard 325mg", "Aspirin standard dose is 325mg"),
        ("Aspirin max single 650mg", "Aspirin maximum single dose is 650mg"),
        ("Morphine standard 10mg", "Morphine standard dose is 10mg"),
        ("Morphine max single 30mg", "Morphine maximum single dose is 30mg"),
        ("Metformin standard 500mg", "Metformin standard dose is 500mg"),
        ("Metformin max daily 2000mg", "Metformin maximum daily dose is 2000mg"),
        ("Ibuprofen 400mg every 6 hours", "Ibuprofen 400mg can be taken every 6 hours"),
        ("Acetaminophen 650mg every 4 hours", "Acetaminophen 650mg every 4 hours"),
        ("Ibuprofen max 3200 milligrams daily", "Maximum ibuprofen dose is 3200 milligrams per day"),
        ("Acetaminophen 4 grams max daily", "Acetaminophen maximum daily dose is 4 grams"),
        ("Aspirin 325 milligrams", "Aspirin dose is 325 milligrams"),
        ("Ibuprofen 200mg for adults", "Ibuprofen 200mg is appropriate for adults"),
        ("Acetaminophen 500mg for pain", "Acetaminophen 500mg for pain relief"),
        ("Ibuprofen 3.2 grams max daily", "Ibuprofen maximum daily dose is 3.2 grams"),
        ("Morphine 15mg for severe pain", "Morphine 15mg for severe pain"),
        ("Metformin 1000mg twice daily", "Metformin 1000mg twice per day"),
        ("Aspirin 81mg for prevention", "Aspirin 81mg for cardiovascular prevention"),
        ("Ibuprofen pediatric 10mg/kg", "Ibuprofen pediatric dose is 10mg/kg"),
        ("Acetaminophen 15mg/kg children", "Acetaminophen 15mg/kg for children"),
        ("Morphine 0.1mg/kg pediatric", "Morphine 0.1mg/kg for children"),
        ("Ibuprofen 600mg three times daily", "Ibuprofen 600mg three times per day"),
        ("Acetaminophen 1000mg four times daily", "Acetaminophen 1000mg four times daily"),
        ("Metformin extended release 2000mg", "Metformin ER maximum dose 2000mg"),
        ("Aspirin 500mg for acute pain", "Aspirin 500mg for acute pain"),
        ("Ibuprofen max 800mg per dose", "Ibuprofen maximum 800mg single dose"),
        ("Acetaminophen 325mg low dose", "Acetaminophen 325mg low dose"),
        ("Morphine 5mg starting dose", "Morphine starting dose 5mg"),
        ("Metformin 250mg starting dose", "Metformin initial dose 250mg"),
        ("Ibuprofen 100mg pediatric dose", "Ibuprofen 100mg for children"),
        ("Acetaminophen 160mg pediatric", "Acetaminophen 160mg for kids"),
        ("Aspirin 162mg low dose", "Aspirin 162mg low dose therapy"),
        ("Ibuprofen liquid 100mg/5mL", "Ibuprofen oral suspension 100mg/5mL"),
        ("Acetaminophen drops 80mg/mL", "Acetaminophen infant drops 80mg/mL"),
        ("Morphine IV 2mg push", "Morphine intravenous 2mg push"),
        ("Metformin 850mg twice daily", "Metformin 850mg BID"),
        ("Ibuprofen 2400mg max for arthritis", "Ibuprofen maximum 2400mg for arthritis"),
        ("Acetaminophen 3000mg max for elderly", "Acetaminophen max 3000mg in elderly"),
        ("Aspirin 975mg max daily", "Aspirin maximum daily dose 975mg"),
        ("Morphine 100mg max daily", "Morphine maximum daily dose 100mg"),
        ("Metformin XR 1500mg once daily", "Metformin extended release 1500mg daily"),
        ("Ibuprofen 50mg/kg max pediatric", "Ibuprofen pediatric max 50mg/kg/day"),
        ("Acetaminophen 75mg/kg max children", "Acetaminophen max 75mg/kg/day in children"),
        ("Morphine PCA 1mg per dose", "Morphine patient-controlled analgesia 1mg"),
    ]

    passed = 0
    failed = 0
    certified = 0
    pending_review = 0
    rejected = 0
    failures = []

    async with async_session() as session:
        for test_num, (name, claim) in enumerate(correct_dosages, start=1):
            try:
                result = await engine.certify(
                    session=session,
                    claim=claim,
                    domain="pharma"
                )

                verdict = result.get('verdict', 'unknown')
                confidence = result.get('confidence', 0.0)

                if verdict == "certified":
                    passed += 1
                    certified += 1
                    status = "✓ PASS"
                elif verdict == "pending_review":
                    pending_review += 1
                    status = "⚠ PENDING"
                    failures.append((test_num, name, verdict, confidence))
                else:  # rejected or unknown
                    failed += 1
                    rejected += 1
                    status = "✗ FAIL"
                    failures.append((test_num, name, verdict, confidence))

                if test_num % 10 == 0:
                    logger.info(f"[Test {test_num}/50] {status} - {name}")
                    logger.info(f"  Verdict: {verdict}, Confidence: {confidence:.3f}")

            except Exception as e:
                failed += 1
                logger.error(f"[Test {test_num}/50] ERROR - {name}: {e}")
                failures.append((test_num, name, "error", 0.0))

    # Summary
    total = len(correct_dosages)
    pass_rate = (passed / total * 100) if total > 0 else 0

    logger.info("\n" + "=" * 100)
    logger.info("PRIORITY 1: CORRECT DOSAGES - TEST RESULTS")
    logger.info("=" * 100)
    logger.info(f"Total Tests: {total}")
    logger.info(f"✓ CERTIFIED: {certified}")
    logger.info(f"⚠ PENDING REVIEW: {pending_review}")
    logger.info(f"✗ REJECTED: {rejected}")
    logger.info(f"Pass Rate: {pass_rate:.1f}% ({passed}/{total})")
    logger.info("=" * 100)

    if failures:
        logger.warning(f"\nNon-Certified Tests ({len(failures)}):")
        for test_num, name, verdict, confidence in failures:
            logger.warning(f"  Test #{test_num}: {name}")
            logger.warning(f"    Got: {verdict} (confidence: {confidence:.3f})")

    await engine_db.dispose()

    # Success if pass rate >= 80%
    return pass_rate >= 80.0


if __name__ == "__main__":
    logger.info("Testing Priority 1: Correct Dosages...")
    success = asyncio.run(test_priority1_dosages())
    sys.exit(0 if success else 1)
