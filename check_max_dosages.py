"""
Check if the key max dosages exist in Neo4j
"""
import sys
from pathlib import Path

sys.path.insert(0, str(Path(__file__).parent))

from loguru import logger
from core.graph import get_neo4j_client


def check_max_dosages():
    """Check specific max dosages for test drugs"""
    neo4j = get_neo4j_client()

    test_cases = [
        ("ibuprofen", 3200, "HAS_MAX_DAILY_DOSE"),
        ("ibuprofen", 5000, "HAS_MAX_DAILY_DOSE"),
        ("acetaminophen", 4000, "HAS_MAX_DAILY_DOSE"),
        ("acetaminophen", 6000, "HAS_MAX_DAILY_DOSE"),
        ("aspirin", 81, "HAS_STANDARD_DOSE"),
    ]

    for drug, value, rel_type in test_cases:
        query = f"""
        MATCH (d:Drug {{generic_name: $drug}})-[:{rel_type}]->(dose:Dosage)
        WHERE dose.value = $value AND dose.unit = 'mg'
        RETURN count(*) as count
        """

        result = neo4j.execute_read(query, {'drug': drug, 'value': value})
        count = result[0]['count'] if result else 0

        status = "✓ EXISTS" if count > 0 else "✗ MISSING"
        logger.info(f"{status}: {drug.upper()} {value}mg via {rel_type} (count={count})")

    # Also check ALL max daily dosages for these drugs
    logger.info(f"\n{'='*100}")
    logger.info("ALL MAX_DAILY_DOSE values:")
    logger.info(f"{'='*100}")

    for drug in ['ibuprofen', 'acetaminophen', 'aspirin']:
        query = """
        MATCH (d:Drug {generic_name: $drug})-[:HAS_MAX_DAILY_DOSE]->(dose:Dosage)
        RETURN dose.value as value, dose.unit as unit, count(*) as count
        ORDER BY dose.value DESC
        """

        result = neo4j.execute_read(query, {'drug': drug})

        if result:
            logger.info(f"\n{drug.upper()}:")
            for record in result:
                logger.info(f"  {record['value']}{record['unit']} (count={record['count']})")
        else:
            logger.warning(f"\n{drug.upper()}: NO MAX_DAILY_DOSE found!")

    neo4j.close()


if __name__ == "__main__":
    check_max_dosages()
