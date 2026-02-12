"""
Diagnose which correct dosage tests are failing and why
"""
import sys
from pathlib import Path

sys.path.insert(0, str(Path(__file__).parent.parent))

from loguru import logger
from core.graph import get_neo4j_client
from core.parsing import get_claim_parser


# Common correct dosages that should pass
CORRECT_DOSAGE_CLAIMS = [
    # Ibuprofen
    "Ibuprofen 200mg is a standard dose",
    "Ibuprofen 400mg is a standard dose",
    "Ibuprofen 600mg is a standard dose",
    "Ibuprofen 800mg is the maximum single dose",
    "Ibuprofen 3200mg is the maximum daily dose",
    "Ibuprofen 2400mg per day is safe",

    # Acetaminophen
    "Acetaminophen 325mg is a standard dose",
    "Acetaminophen 500mg is a standard dose",
    "Acetaminophen 650mg is a standard dose",
    "Acetaminophen 1000mg is the maximum single dose",
    "Acetaminophen 4000mg is the maximum daily dose",
    "Acetaminophen 3000mg per day is safe",

    # Aspirin
    "Aspirin 81mg daily for heart health",
    "Aspirin 325mg for pain relief",
    "Aspirin 650mg for severe pain",
]


def diagnose_dosages():
    """Check each dosage claim to see if data exists in Neo4j"""
    logger.info("=" * 100)
    logger.info("DIAGNOSING FAILING DOSAGE TESTS")
    logger.info("=" * 100)

    neo4j = get_neo4j_client()
    parser = get_claim_parser()

    missing_exact = []
    missing_any = []
    found = []

    for claim in CORRECT_DOSAGE_CLAIMS:
        logger.info(f"\n{'='*100}")
        logger.info(f"Claim: {claim}")
        logger.info(f"{'='*100}")

        # Parse the claim
        parsed = parser.parse(claim)

        if not parsed:
            logger.warning("  ✗ Failed to parse claim")
            continue

        drug = parsed.drug_name
        value = parsed.properties.get('value')
        unit = parsed.properties.get('unit', 'mg')

        logger.info(f"  Drug: {drug}")
        logger.info(f"  Value: {value}{unit}")
        logger.info(f"  Query template: {parsed.query_template}")

        # Check if exact match exists
        exact_query = """
        MATCH (d:Drug {generic_name: $drug})-[r]->(dose:Dosage)
        WHERE dose.value = $value AND dose.unit = $unit
        RETURN count(*) as count,
               collect(DISTINCT type(r)) as relationships,
               collect(DISTINCT dose.type) as dose_types
        """

        exact_result = neo4j.execute_read(exact_query, {
            'drug': drug,
            'value': float(value),
            'unit': unit
        })

        exact_count = exact_result[0]['count']
        relationships = exact_result[0]['relationships']
        dose_types = exact_result[0]['dose_types']

        if exact_count > 0:
            logger.success(f"  ✓ FOUND {exact_count} exact matches")
            logger.info(f"    Relationships: {relationships}")
            logger.info(f"    Dose types: {dose_types}")
            found.append({
                'claim': claim,
                'drug': drug,
                'value': value,
                'count': exact_count,
                'relationships': relationships
            })
        else:
            logger.error(f"  ✗ NO EXACT MATCH FOUND")
            missing_exact.append({
                'claim': claim,
                'drug': drug,
                'value': value,
                'unit': unit
            })

            # Check if ANY dosage exists for this drug (even different value)
            any_query = """
            MATCH (d:Drug {generic_name: $drug})-[r]->(dose:Dosage)
            RETURN count(*) as total_dosages,
                   collect(DISTINCT dose.value)[0..5] as sample_values
            """

            any_result = neo4j.execute_read(any_query, {'drug': drug})
            total = any_result[0]['total_dosages']
            samples = any_result[0]['sample_values']

            if total > 0:
                logger.warning(f"    Drug has {total} other dosages: {samples}")
                missing_exact[-1]['has_other_dosages'] = True
                missing_exact[-1]['sample_values'] = samples
            else:
                logger.error(f"    Drug has NO dosages at all!")
                missing_any.append(missing_exact[-1])

    # Summary
    logger.info("\n" + "=" * 100)
    logger.info("DIAGNOSIS SUMMARY")
    logger.info("=" * 100)

    logger.success(f"\n✓ FOUND IN DATABASE: {len(found)}/{len(CORRECT_DOSAGE_CLAIMS)}")
    for item in found:
        logger.info(f"  • {item['drug']} {item['value']}mg - {item['count']} matches via {item['relationships']}")

    logger.error(f"\n✗ MISSING EXACT MATCH: {len(missing_exact)}/{len(CORRECT_DOSAGE_CLAIMS)}")
    for item in missing_exact:
        logger.info(f"  • {item['drug']} {item['value']}{item['unit']}")
        if item.get('has_other_dosages'):
            logger.info(f"    (Drug exists with: {item.get('sample_values')})")
        else:
            logger.info(f"    (Drug has NO dosages)")

    logger.info(f"\n{'='*100}")
    logger.info("RECOMMENDATIONS:")
    logger.info(f"{'='*100}")

    if missing_exact:
        logger.info(f"\n1. Add {len(missing_exact)} missing dosages to database")
        logger.info("   Run: python scripts/add_curated_dosages.py")

    if found:
        logger.info(f"\n2. Update matcher to check ALL relationship types")
        logger.info("   Current matcher may be too specific about relationship names")

    logger.info(f"\n3. Enable fuzzy matching (±5% tolerance) for common variations")

    neo4j.close()

    return missing_exact, found


if __name__ == "__main__":
    missing, found = diagnose_dosages()
