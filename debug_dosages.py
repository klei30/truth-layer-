"""
Debug script to check what dosages exist in Neo4j for test drugs
"""
import sys
from pathlib import Path

sys.path.insert(0, str(Path(__file__).parent))

from loguru import logger
from core.graph import get_neo4j_client


def debug_drug_dosages():
    """Check what dosages exist for problematic drugs"""
    neo4j = get_neo4j_client()

    drugs = ['ibuprofen', 'acetaminophen', 'aspirin']

    for drug in drugs:
        logger.info(f"\n{'='*100}")
        logger.info(f"DOSAGES FOR: {drug.upper()}")
        logger.info(f"{'='*100}")

        query = """
        MATCH (d:Drug {generic_name: $drug})-[r]->(dose:Dosage)
        RETURN type(r) as relationship,
               dose.value as value,
               dose.unit as unit,
               dose.type as dose_type,
               dose.original_statement as statement
        ORDER BY dose.value
        LIMIT 20
        """

        result = neo4j.execute_read(query, {'drug': drug})

        if result:
            for record in result:
                logger.info(f"  {record['relationship']}: {record['value']}{record['unit']} ({record['dose_type']})")
                if record['statement']:
                    logger.info(f"    Statement: {record['statement'][:150]}...")
        else:
            logger.warning(f"  No dosages found for {drug}")

    neo4j.close()


if __name__ == "__main__":
    debug_drug_dosages()
