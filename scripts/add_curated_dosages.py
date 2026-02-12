"""
Add curated dosages for common drugs to fill gaps
"""
import sys
from pathlib import Path

sys.path.insert(0, str(Path(__file__).parent.parent))

from loguru import logger
from core.graph import get_neo4j_client


# Curated dosages from FDA guidelines and clinical practice
CURATED_DOSAGES = {
    'ibuprofen': [
        # Most common OTC strength
        {'value': 200, 'type': 'standard', 'relationships': ['HAS_STANDARD_DOSE'],
         'source': 'OTC tablet', 'statement': 'Ibuprofen 200mg is the most common over-the-counter tablet strength for pain and fever relief.'},
    ],
    'acetaminophen': [
        # Safe daily limits below maximum
        {'value': 3000, 'type': 'daily', 'relationships': ['HAS_DAILY_DOSE', 'HAS_STANDARD_DOSE'],
         'source': 'FDA conservative limit', 'statement': 'Acetaminophen 3000mg per day is a safer conservative limit, below the FDA maximum of 4000mg.'},
    ],
    'aspirin': [
        # Low-dose for cardiovascular prevention
        {'value': 81, 'type': 'standard', 'relationships': ['HAS_STANDARD_DOSE'],
         'source': 'Low-dose aspirin', 'statement': 'Aspirin 81mg (baby aspirin) is used daily for cardiovascular disease prevention.'},
        # Common pain relief strength
        {'value': 650, 'type': 'standard', 'relationships': ['HAS_STANDARD_DOSE'],
         'source': 'Pain relief dose', 'statement': 'Aspirin 650mg is a common dose for pain relief, equivalent to two 325mg tablets.'},
    ],
}


def add_curated_dosages():
    """Add missing curated dosages to Neo4j"""
    logger.info("=" * 100)
    logger.info("ADDING CURATED DOSAGES")
    logger.info("=" * 100)

    neo4j = get_neo4j_client()

    total_added = 0

    for drug, dosages in CURATED_DOSAGES.items():
        logger.info(f"\n{'='*100}")
        logger.info(f"Drug: {drug.upper()}")
        logger.info(f"{'='*100}")

        for dosage_info in dosages:
            value = dosage_info['value']
            dose_type = dosage_info['type']
            relationships = dosage_info['relationships']
            source = dosage_info['source']
            statement = dosage_info['statement']

            # Check if already exists
            check_query = """
            MATCH (d:Drug {generic_name: $drug})-[r]->(dose:Dosage)
            WHERE dose.value = $value AND dose.unit = 'mg'
            RETURN count(*) as count
            """

            result = neo4j.execute_read(check_query, {
                'drug': drug,
                'value': float(value)
            })

            exists = result[0]['count'] > 0

            if exists:
                logger.info(f"  ✓ {value}mg already exists - skipping")
                continue

            # Add dosage with all relationship types
            logger.info(f"  + Adding {value}mg ({dose_type}) via {relationships}")

            # First create the dosage node
            create_query = """
            MATCH (d:Drug {generic_name: $drug})
            CREATE (dose:Dosage {
                value: $value,
                unit: 'mg',
                type: $dose_type,
                source: $source,
                original_statement: $statement,
                fact_id: $fact_id,
                curated: true
            })
            RETURN id(dose) as dose_id
            """

            dose_result = neo4j.execute_write(create_query, {
                'drug': drug,
                'value': float(value),
                'dose_type': dose_type,
                'source': source,
                'statement': statement,
                'fact_id': f'CURATED-{drug.upper()}-{value}'
            })

            dose_id = dose_result[0]['dose_id']

            # Add all relationship types
            for rel_type in relationships:
                rel_query = f"""
                MATCH (d:Drug {{generic_name: $drug}})
                MATCH (dose:Dosage) WHERE id(dose) = $dose_id
                MERGE (d)-[:{rel_type}]->(dose)
                """

                neo4j.execute_write(rel_query, {
                    'drug': drug,
                    'dose_id': dose_id
                })

                logger.info(f"    ✓ Created {rel_type} relationship")

            total_added += 1

    logger.info("\n" + "=" * 100)
    logger.success(f"✓ Added {total_added} curated dosages")
    logger.info("=" * 100)

    # Verify
    logger.info("\nVerifying additions:")
    for drug in CURATED_DOSAGES.keys():
        verify_query = """
        MATCH (d:Drug {generic_name: $drug})-[r]->(dose:Dosage)
        WHERE dose.curated = true
        RETURN dose.value as value,
               collect(DISTINCT type(r)) as relationships
        ORDER BY dose.value
        """

        results = neo4j.execute_read(verify_query, {'drug': drug})

        if results:
            logger.info(f"\n  {drug.upper()} curated dosages:")
            for record in results:
                logger.info(f"    • {record['value']}mg via {record['relationships']}")

    neo4j.close()

    logger.success(f"\n✅ CURATED DOSAGES ADDED!")
    return total_added


if __name__ == "__main__":
    added = add_curated_dosages()
