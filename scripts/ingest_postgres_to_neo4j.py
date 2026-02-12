"""
Ingest existing PostgreSQL facts into Neo4j knowledge graph
Reads from facts table and creates structured nodes and relationships
"""
import sys
import asyncio
from pathlib import Path

# Add parent directory to path
sys.path.insert(0, str(Path(__file__).parent.parent))

from sqlalchemy.ext.asyncio import create_async_engine, AsyncSession
from sqlalchemy.orm import sessionmaker
from sqlalchemy import select
from loguru import logger

from db.models import Fact
from core.graph import get_neo4j_client
from core.ingestion import get_fda_parser
from config import settings


async def ingest_facts_to_neo4j(batch_size: int = 100, limit: Optional[int] = None):
    """
    Ingest facts from PostgreSQL to Neo4j.

    Args:
        batch_size: Number of facts to process in each batch
        limit: Maximum number of facts to ingest (None for all)
    """
    logger.info("=" * 60)
    logger.info("Ingesting PostgreSQL Facts to Neo4j Knowledge Graph")
    logger.info("=" * 60)

    # Connect to PostgreSQL
    engine = create_async_engine(settings.database_url, echo=False)
    async_session = sessionmaker(
        engine, class_=AsyncSession, expire_on_commit=False
    )

    # Connect to Neo4j
    neo4j_client = get_neo4j_client()

    # Get FDA parser
    fda_parser = get_fda_parser()

    # Initialize counters
    total_facts = 0
    total_nodes = 0
    total_relationships = 0
    processed = 0

    try:
        async with async_session() as session:
            # Count total facts
            count_query = select(Fact).where(Fact.domain == "pharma")
            if limit:
                count_query = count_query.limit(limit)

            result = await session.execute(count_query)
            facts = result.scalars().all()
            total_facts = len(facts)

            logger.info(f"Found {total_facts} pharmaceutical facts to ingest")

            # Process in batches
            for i in range(0, total_facts, batch_size):
                batch = facts[i:i+batch_size]
                batch_num = i // batch_size + 1
                total_batches = (total_facts + batch_size - 1) // batch_size

                logger.info(f"\nProcessing batch {batch_num}/{total_batches} ({len(batch)} facts)")

                # Prepare Cypher queries for batch
                queries = []

                for fact in batch:
                    # Create Drug node (MERGE ensures uniqueness)
                    drug_name = fact.drug_name.upper() if fact.drug_name else "UNKNOWN"

                    # Create drug node query
                    drug_query = """
                    MERGE (d:Drug {name: $drug_name})
                    ON CREATE SET
                        d.generic_name = $generic_name,
                        d.created_at = datetime()
                    RETURN d
                    """
                    queries.append((drug_query, {
                        'drug_name': drug_name,
                        'generic_name': drug_name.lower()
                    }))

                    # Parse fact based on category
                    if fact.category == "dosage":
                        node_queries = create_dosage_node(drug_name, fact.statement)
                        queries.extend(node_queries)
                    elif fact.category == "indication":
                        node_queries = create_indication_node(drug_name, fact.statement)
                        queries.extend(node_queries)
                    elif fact.category == "warning":
                        node_queries = create_warning_node(drug_name, fact.statement)
                        queries.extend(node_queries)
                    elif fact.category == "contraindication":
                        node_queries = create_contraindication_node(drug_name, fact.statement)
                        queries.extend(node_queries)

                # Execute batch
                if queries:
                    try:
                        count = neo4j_client.batch_execute_write(queries)
                        total_nodes += count
                        processed += len(batch)
                        logger.success(f"  Batch {batch_num}: Created {count} nodes/relationships")
                    except Exception as e:
                        logger.error(f"  Batch {batch_num} failed: {e}")

                # Progress update
                progress = (processed / total_facts) * 100
                logger.info(f"  Progress: {processed}/{total_facts} ({progress:.1f}%)")

        logger.success("\n" + "=" * 60)
        logger.success(f"Ingestion Complete!")
        logger.success(f"  Total facts processed: {processed}")
        logger.success(f"  Total nodes/relationships created: {total_nodes}")
        logger.success("=" * 60)

        return True

    except Exception as e:
        logger.error(f"Ingestion failed: {e}")
        import traceback
        traceback.print_exc()
        return False
    finally:
        await engine.dispose()
        neo4j_client.close()


def create_dosage_node(drug_name: str, statement: str) -> List[Tuple[str, Dict]]:
    """Create Dosage node and relationship from statement"""
    queries = []

    # Extract dosage value using regex
    import re
    match = re.search(r'(\d+)\s*([a-zA-Z]+)', statement)

    if match:
        value = int(match.group(1))
        unit = match.group(2).lower()

        # Determine relationship type
        if 'maximum' in statement.lower() or 'max' in statement.lower():
            relationship = 'HAS_MAX_DAILY_DOSE'
        else:
            relationship = 'HAS_DOSE'

        # Create Dosage node and relationship
        query = """
        MATCH (d:Drug {name: $drug_name})
        MERGE (dose:Dosage {value: $value, unit: $unit, patient_type: $patient_type})
        ON CREATE SET
            dose.frequency = $frequency,
            dose.created_at = datetime()
        MERGE (d)-[r:%s]->(dose)
        ON CREATE SET r.source = 'FDA', r.confidence = 1.0
        RETURN dose
        """ % relationship

        queries.append((query, {
            'drug_name': drug_name,
            'value': value,
            'unit': unit,
            'frequency': 'daily',
            'patient_type': 'adult'
        }))

    return queries


def create_indication_node(drug_name: str, statement: str) -> List[Tuple[str, Dict]]:
    """Create Indication node and relationship from statement"""
    queries = []

    # Extract condition from statement
    condition = extract_condition(statement)
    severity = extract_severity(statement)

    if condition:
        query = """
        MATCH (d:Drug {name: $drug_name})
        MERGE (i:Indication {condition: $condition})
        ON CREATE SET
            i.severity = $severity,
            i.description = $description,
            i.created_at = datetime()
        MERGE (d)-[r:TREATS]->(i)
        ON CREATE SET r.source = 'FDA', r.confidence = 1.0
        RETURN i
        """

        queries.append((query, {
            'drug_name': drug_name,
            'condition': condition,
            'severity': severity or 'moderate',
            'description': statement[:200]
        }))

    return queries


def create_warning_node(drug_name: str, statement: str) -> List[Tuple[str, Dict]]:
    """Create Warning node and relationship from statement"""
    queries = []

    # Extract warning type
    warning_type = classify_warning(statement)
    severity = extract_severity(statement) or 'moderate'

    query = """
    MATCH (d:Drug {name: $drug_name})
    MERGE (w:Warning {type: $warning_type, description: $description})
    ON CREATE SET
        w.severity = $severity,
        w.created_at = datetime()
    MERGE (d)-[r:HAS_WARNING]->(w)
    ON CREATE SET r.source = 'FDA', r.confidence = 1.0
    RETURN w
    """

    queries.append((query, {
        'drug_name': drug_name,
        'warning_type': warning_type,
        'description': statement[:200],
        'severity': severity
    }))

    return queries


def create_contraindication_node(drug_name: str, statement: str) -> List[Tuple[str, Dict]]:
    """Create Contraindication node and relationship from statement"""
    queries = []

    # Extract condition to avoid
    condition = extract_condition(statement)

    if condition:
        query = """
        MATCH (d:Drug {name: $drug_name})
        MERGE (c:Contraindication {condition: $condition})
        ON CREATE SET
            c.reason = $reason,
            c.severity = 'high',
            c.created_at = datetime()
        MERGE (d)-[r:CONTRAINDICATED_WITH]->(c)
        ON CREATE SET r.source = 'FDA', r.confidence = 1.0
        RETURN c
        """

        queries.append((query, {
            'drug_name': drug_name,
            'condition': condition,
            'reason': statement[:200]
        }))

    return queries


def extract_condition(text: str) -> str:
    """Extract medical condition from text"""
    text_lower = text.lower()

    # Common conditions
    conditions = {
        'pain': 'pain',
        'fever': 'fever',
        'diabetes': 'diabetes',
        'hypertension': 'hypertension',
        'depression': 'depression',
        'anxiety': 'anxiety',
        'infection': 'infection',
        'inflammation': 'inflammation'
    }

    for keyword, condition in conditions.items():
        if keyword in text_lower:
            return condition

    # Default: extract first meaningful words
    words = text_lower.split()
    if words:
        return ' '.join(words[:3])

    return 'unknown'


def extract_severity(text: str) -> Optional[str]:
    """Extract severity from text"""
    text_lower = text.lower()

    if 'severe' in text_lower or 'serious' in text_lower:
        return 'severe'
    elif 'moderate' in text_lower:
        return 'moderate'
    elif 'mild' in text_lower:
        return 'mild'

    return None


def classify_warning(text: str) -> str:
    """Classify warning type"""
    text_lower = text.lower()

    if 'liver' in text_lower or 'hepatic' in text_lower:
        return 'liver_warning'
    elif 'kidney' in text_lower or 'renal' in text_lower:
        return 'kidney_warning'
    elif 'bleeding' in text_lower:
        return 'bleeding_warning'
    elif 'allergy' in text_lower or 'allergic' in text_lower:
        return 'allergy_warning'
    else:
        return 'adverse_reaction'


if __name__ == "__main__":
    from typing import Optional

    # Parse command line arguments
    import argparse
    parser = argparse.ArgumentParser(description='Ingest PostgreSQL facts to Neo4j')
    parser.add_argument('--batch-size', type=int, default=100, help='Batch size (default: 100)')
    parser.add_argument('--limit', type=int, default=None, help='Limit number of facts (default: all)')

    args = parser.parse_args()

    success = asyncio.run(ingest_facts_to_neo4j(
        batch_size=args.batch_size,
        limit=args.limit
    ))

    sys.exit(0 if success else 1)
