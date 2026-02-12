"""
Cleanup script to remove bad/toxic dosages from Neo4j
Fixes false positives by removing unsafe dosages extracted from warning text
"""
import sys
from pathlib import Path

sys.path.insert(0, str(Path(__file__).parent.parent))

from loguru import logger
from core.graph import get_neo4j_client
from core.validation import is_toxic_dose, SAFE_DOSAGE_RANGES


def cleanup_bad_dosages():
    """Remove toxic and implausibly small dosages from Neo4j"""
    logger.info("=" * 100)
    logger.info("CLEANING UP BAD DOSAGES FROM NEO4J")
    logger.info("=" * 100)

    neo4j = get_neo4j_client()

    try:
        # Get all dosages for validation
        query = """
        MATCH (d:Drug)-[r]->(dose:Dosage)
        RETURN d.generic_name as drug,
               type(r) as relationship,
               dose.value as value,
               dose.unit as unit,
               dose.type as dose_type,
               id(dose) as dose_id
        """

        logger.info("\nFetching all dosages from Neo4j...")
        results = neo4j.execute_read(query)
        logger.info(f"✓ Found {len(results)} dosages")

        # Categorize dosages to remove
        to_remove = []
        toxic_count = 0
        sub_therapeutic_count = 0

        logger.info("\nValidating dosages...")
        for record in results:
            drug = record['drug']
            value = record['value']
            dose_type = record['dose_type']
            dose_id = record['dose_id']

            if drug not in SAFE_DOSAGE_RANGES:
                continue  # Skip unknown drugs

            ranges = SAFE_DOSAGE_RANGES[drug]

            # Check if toxic
            if dose_type in ['max_daily', 'daily'] and value > ranges['max_daily'] * 1.1:
                to_remove.append({
                    'drug': drug,
                    'value': value,
                    'dose_type': dose_type,
                    'dose_id': dose_id,
                    'reason': 'toxic'
                })
                toxic_count += 1

            elif dose_type in ['max_single', 'single'] and value > ranges['max_single'] * 1.1:
                to_remove.append({
                    'drug': drug,
                    'value': value,
                    'dose_type': dose_type,
                    'dose_id': dose_id,
                    'reason': 'toxic'
                })
                toxic_count += 1

            # Check if sub-therapeutic
            elif value < ranges['min_therapeutic']:
                to_remove.append({
                    'drug': drug,
                    'value': value,
                    'dose_type': dose_type,
                    'dose_id': dose_id,
                    'reason': 'sub_therapeutic'
                })
                sub_therapeutic_count += 1

        logger.info(f"\nFound {len(to_remove)} bad dosages:")
        logger.info(f"  Toxic/excessive: {toxic_count}")
        logger.info(f"  Sub-therapeutic: {sub_therapeutic_count}")

        if not to_remove:
            logger.success("\n✓ No bad dosages found - database is clean!")
            return

        # Show samples
        logger.info("\nSample bad dosages to remove:")
        for item in to_remove[:10]:
            logger.info(f"  {item['drug']} {item['value']}mg ({item['dose_type']}) - {item['reason']}")

        # Remove bad dosages
        logger.info(f"\nRemoving {len(to_remove)} bad dosages...")

        for i, item in enumerate(to_remove):
            delete_query = """
            MATCH (dose:Dosage)
            WHERE id(dose) = $dose_id
            DETACH DELETE dose
            """
            neo4j.execute_write(delete_query, {'dose_id': item['dose_id']})

            if (i + 1) % 100 == 0:
                logger.info(f"  Removed {i+1}/{len(to_remove)} dosages...")

        logger.success(f"\n✓ Removed {len(to_remove)} bad dosages")

        # Show summary after cleanup
        logger.info("\n" + "=" * 100)
        logger.info("CLEANUP COMPLETE - VERIFYING RESULTS")
        logger.info("=" * 100)

        for drug in SAFE_DOSAGE_RANGES.keys():
            verify_query = """
            MATCH (d:Drug {generic_name: $drug})-[:HAS_MAX_DAILY_DOSE]->(dose:Dosage)
            RETURN dose.value as value, count(*) as count
            ORDER BY dose.value DESC
            """

            results = neo4j.execute_read(verify_query, {'drug': drug})

            if results:
                logger.info(f"\n{drug.upper()} max_daily_dose values:")
                for record in results:
                    value = record['value']
                    count = record['count']
                    max_safe = SAFE_DOSAGE_RANGES[drug]['max_daily']
                    status = "✓" if value <= max_safe else "✗ TOXIC!"
                    logger.info(f"  {status} {value}mg (count={count})")

        logger.success("\n✅ CLEANUP COMPLETE!")

    except Exception as e:
        logger.error(f"Error during cleanup: {e}")
        import traceback
        traceback.print_exc()

    finally:
        neo4j.close()


if __name__ == "__main__":
    cleanup_bad_dosages()
