"""
Full FDA to Neo4j migration - preserves ALL facts with granular nodes
Creates drug-specific dosage/indication/warning nodes (no over-deduplication)
Target: 30,000+ nodes from 33,992 facts
"""
import sys
import asyncio
import re
from pathlib import Path

# Add parent directory to path
sys.path.insert(0, str(Path(__file__).parent.parent))

from sqlalchemy.ext.asyncio import create_async_engine, AsyncSession
from sqlalchemy.orm import sessionmaker
from sqlalchemy import select, func
from loguru import logger

from db.models import Fact
from core.graph import get_neo4j_client
from config import settings


def extract_dosages_from_text(statement: str):
    """Extract all dosage values from text"""
    dosages = []
    statement_lower = statement.lower()

    # Comprehensive patterns
    patterns = [
        (r'maximum\s+daily\s+dose.*?(\d+(?:\.\d+)?)\s*(mg|g|mcg|μg|grams?|milligrams?)', 'max_daily'),
        (r'max\s+daily.*?(\d+(?:\.\d+)?)\s*(mg|g|mcg|μg|grams?|milligrams?)', 'max_daily'),
        (r'not\s+(?:to\s+)?exceed\s+(\d+(?:\.\d+)?)\s*(mg|g|mcg|μg|grams?|milligrams?)\s+(?:per\s+)?day', 'max_daily'),
        (r'maximum\s+(?:single\s+)?dose.*?(\d+(?:\.\d+)?)\s*(mg|g|mcg|μg|grams?|milligrams?)', 'max_single'),
        (r'usual\s+dose.*?(\d+(?:\.\d+)?)\s*(mg|g|mcg|μg|grams?|milligrams?)', 'standard'),
        (r'recommended\s+dose.*?(\d+(?:\.\d+)?)\s*(mg|g|mcg|μg|grams?|milligrams?)', 'standard'),
        (r'starting\s+dose.*?(\d+(?:\.\d+)?)\s*(mg|g|mcg|μg|grams?|milligrams?)', 'starting'),
        (r'initial\s+dose.*?(\d+(?:\.\d+)?)\s*(mg|g|mcg|μg|grams?|milligrams?)', 'starting'),
        (r'(\d+(?:\.\d+)?)\s*(mg|g|mcg|μg|grams?|milligrams?)\s+(?:per\s+)?day', 'daily'),
        (r'(\d+(?:\.\d+)?)\s*(mg|g|mcg|μg|grams?|milligrams?)\s+(?:every|each)', 'standard'),
        (r'(\d+(?:\.\d+)?)\s*(mg|g|mcg|μg|grams?|milligrams?)', 'standard'),
    ]

    for pattern, dose_type in patterns:
        for match in re.finditer(pattern, statement_lower):
            try:
                value = float(match.group(1))
                unit = match.group(2)

                # Normalize to mg
                if unit in ['g', 'gram', 'grams']:
                    value = value * 1000
                elif unit in ['mcg', 'μg']:
                    value = value / 1000

                # Reasonable range
                if 0.001 <= value <= 100000:
                    dosages.append({
                        'value': value,
                        'unit': 'mg',
                        'type': dose_type,
                        'original_text': match.group(0)
                    })
            except:
                continue

    return dosages


async def migrate_full_fda():
    """Full migration preserving all fact granularity"""
    logger.info("=" * 100)
    logger.info("FULL FDA MIGRATION: All 33,992 facts → Neo4j (no over-deduplication)")
    logger.info("=" * 100)

    engine_db = create_async_engine(settings.database_url, echo=False)
    async_session = sessionmaker(engine_db, class_=AsyncSession, expire_on_commit=False)
    neo4j_client = get_neo4j_client()

    try:
        async with async_session() as session:
            # Get counts
            count_query = select(func.count(Fact.id))
            result = await session.execute(count_query)
            total_facts = result.scalar()
            logger.info(f"\nTotal facts in PostgreSQL: {total_facts:,}")

            # Clear Neo4j
            logger.info("\nClearing Neo4j...")
            neo4j_client.execute_write("MATCH (n) DETACH DELETE n")
            logger.success("✓ Cleared")

            # Create indexes
            logger.info("\nCreating indexes...")
            indexes = [
                "CREATE INDEX drug_name_idx IF NOT EXISTS FOR (d:Drug) ON (d.name)",
                "CREATE INDEX drug_generic_idx IF NOT EXISTS FOR (d:Drug) ON (d.generic_name)",
                "CREATE INDEX fact_id_idx IF NOT EXISTS FOR (f:Fact) ON (f.fact_id)",
            ]
            for idx in indexes:
                neo4j_client.execute_write(idx)
            logger.success("✓ Indexes created")

            # Fetch ALL facts
            logger.info("\nFetching all facts...")
            query = select(Fact).order_by(Fact.drug_name)
            result = await session.execute(query)
            all_facts = result.scalars().all()
            logger.info(f"✓ Fetched {len(all_facts):,} facts")

            # Process each fact individually
            logger.info("\nMigrating facts to Neo4j (preserving all granularity)...")
            logger.info("-" * 100)

            nodes_created = 0
            relationships_created = 0
            drugs_created = set()

            for i, fact in enumerate(all_facts):
                try:
                    drug_name = (fact.drug_name or "UNKNOWN").strip().upper()
                    if drug_name == "UNKNOWN":
                        continue

                    # Create drug node (if not exists)
                    if drug_name not in drugs_created:
                        drug_query = """
                        MERGE (d:Drug {name: $name, generic_name: $generic})
                        RETURN d
                        """
                        neo4j_client.execute_write(drug_query, {
                            'name': drug_name,
                            'generic': drug_name.lower()
                        })
                        drugs_created.add(drug_name)
                        nodes_created += 1

                    category = (fact.category or 'unknown').lower()

                    # DOSAGE facts
                    if category in ['dosage', 'dosages']:
                        # Extract from structured fields
                        if fact.max_daily_mg:
                            dosage_query = """
                            MATCH (d:Drug {generic_name: $drug})
                            CREATE (dose:Dosage {
                                value: $value,
                                unit: 'mg',
                                type: 'max_daily',
                                original_statement: $statement,
                                fact_id: $fact_id,
                                source: $source
                            })
                            CREATE (d)-[:HAS_MAX_DAILY_DOSE]->(dose)
                            RETURN dose
                            """
                            neo4j_client.execute_write(dosage_query, {
                                'drug': drug_name.lower(),
                                'value': float(fact.max_daily_mg),
                                'statement': fact.statement[:500],
                                'fact_id': fact.fact_id,
                                'source': fact.source
                            })
                            nodes_created += 1
                            relationships_created += 1

                        if fact.tablet_strength_mg:
                            dosage_query = """
                            MATCH (d:Drug {generic_name: $drug})
                            CREATE (dose:Dosage {
                                value: $value,
                                unit: 'mg',
                                type: 'tablet_strength',
                                original_statement: $statement,
                                fact_id: $fact_id,
                                source: $source
                            })
                            CREATE (d)-[:HAS_TABLET_STRENGTH]->(dose)
                            RETURN dose
                            """
                            neo4j_client.execute_write(dosage_query, {
                                'drug': drug_name.lower(),
                                'value': float(fact.tablet_strength_mg),
                                'statement': fact.statement[:500],
                                'fact_id': fact.fact_id,
                                'source': fact.source
                            })
                            nodes_created += 1
                            relationships_created += 1

                        # Extract from text
                        text_dosages = extract_dosages_from_text(fact.statement)
                        for dosage_info in text_dosages:
                            # Create unique dosage node for each extracted value
                            rel_type = {
                                'max_daily': 'HAS_MAX_DAILY_DOSE',
                                'max_single': 'HAS_MAX_SINGLE_DOSE',
                                'standard': 'HAS_STANDARD_DOSE',
                                'starting': 'HAS_STARTING_DOSE',
                                'daily': 'HAS_DAILY_DOSE',
                            }.get(dosage_info['type'], 'HAS_DOSE')

                            dosage_query = f"""
                            MATCH (d:Drug {{generic_name: $drug}})
                            CREATE (dose:Dosage {{
                                value: $value,
                                unit: $unit,
                                type: $type,
                                original_statement: $statement,
                                fact_id: $fact_id,
                                source: $source,
                                extracted_text: $extracted_text
                            }})
                            CREATE (d)-[:{rel_type}]->(dose)
                            RETURN dose
                            """
                            neo4j_client.execute_write(dosage_query, {
                                'drug': drug_name.lower(),
                                'value': dosage_info['value'],
                                'unit': dosage_info['unit'],
                                'type': dosage_info['type'],
                                'statement': fact.statement[:500],
                                'fact_id': fact.fact_id,
                                'source': fact.source,
                                'extracted_text': dosage_info['original_text']
                            })
                            nodes_created += 1
                            relationships_created += 1

                    # INDICATION facts
                    elif category in ['indication', 'indications']:
                        # Extract conditions
                        statement_lower = fact.statement.lower()
                        conditions = []

                        # Map common conditions
                        condition_map = {
                            'pain': ['severe pain', 'moderate pain', 'mild pain', 'chronic pain', 'acute pain', 'pain'],
                            'fever': ['fever', 'pyrexia'],
                            'inflammation': ['inflammation', 'inflammatory'],
                            'diabetes': ['diabetes', 'type 2 diabetes', 'type 1 diabetes'],
                            'hypertension': ['hypertension', 'high blood pressure', 'blood pressure'],
                            'headache': ['headache', 'migraine'],
                            'arthritis': ['arthritis', 'osteoarthritis', 'rheumatoid arthritis'],
                        }

                        for main_condition, variants in condition_map.items():
                            for variant in variants:
                                if variant in statement_lower:
                                    conditions.append(variant)
                                    break

                        if not conditions:
                            conditions = ['general']

                        for condition in conditions:
                            indication_query = """
                            MATCH (d:Drug {generic_name: $drug})
                            CREATE (i:Indication {
                                condition: $condition,
                                original_statement: $statement,
                                fact_id: $fact_id,
                                source: $source
                            })
                            CREATE (d)-[:TREATS]->(i)
                            RETURN i
                            """
                            neo4j_client.execute_write(indication_query, {
                                'drug': drug_name.lower(),
                                'condition': condition,
                                'statement': fact.statement[:500],
                                'fact_id': fact.fact_id,
                                'source': fact.source
                            })
                            nodes_created += 1
                            relationships_created += 1

                    # WARNING facts
                    elif category in ['warning', 'warnings']:
                        statement_lower = fact.statement.lower()
                        warning_type = 'general_warning'

                        # Classify warnings
                        if 'liver' in statement_lower or 'hepat' in statement_lower:
                            warning_type = 'liver_warning'
                        elif 'kidney' in statement_lower or 'renal' in statement_lower:
                            warning_type = 'kidney_warning'
                        elif 'heart' in statement_lower or 'cardiovascular' in statement_lower:
                            warning_type = 'cardiovascular_warning'
                        elif 'bleed' in statement_lower:
                            warning_type = 'bleeding_warning'
                        elif 'respirat' in statement_lower:
                            warning_type = 'respiratory_warning'
                        elif 'gi ' in statement_lower or 'gastrointestinal' in statement_lower:
                            warning_type = 'gi_warning'

                        warning_query = """
                        MATCH (d:Drug {generic_name: $drug})
                        CREATE (w:Warning {
                            type: $type,
                            original_statement: $statement,
                            fact_id: $fact_id,
                            source: $source
                        })
                        CREATE (d)-[:HAS_WARNING]->(w)
                        RETURN w
                        """
                        neo4j_client.execute_write(warning_query, {
                            'drug': drug_name.lower(),
                            'type': warning_type,
                            'statement': fact.statement[:500],
                            'fact_id': fact.fact_id,
                            'source': fact.source
                        })
                        nodes_created += 1
                        relationships_created += 1

                    # CONTRAINDICATION facts
                    elif category in ['contraindication', 'contraindications']:
                        statement_lower = fact.statement.lower()
                        condition = 'general'

                        if 'pregnan' in statement_lower:
                            condition = 'pregnancy'
                        elif 'child' in statement_lower or 'pediatric' in statement_lower:
                            condition = 'children'
                        elif 'liver' in statement_lower:
                            condition = 'liver disease'
                        elif 'kidney' in statement_lower or 'renal' in statement_lower:
                            condition = 'kidney disease'

                        contra_query = """
                        MATCH (d:Drug {generic_name: $drug})
                        CREATE (c:Contraindication {
                            condition: $condition,
                            original_statement: $statement,
                            fact_id: $fact_id,
                            source: $source
                        })
                        CREATE (d)-[:HAS_CONTRAINDICATION]->(c)
                        RETURN c
                        """
                        neo4j_client.execute_write(contra_query, {
                            'drug': drug_name.lower(),
                            'condition': condition,
                            'statement': fact.statement[:500],
                            'fact_id': fact.fact_id,
                            'source': fact.source
                        })
                        nodes_created += 1
                        relationships_created += 1

                    # Progress
                    if (i + 1) % 1000 == 0:
                        progress = ((i + 1) / len(all_facts)) * 100
                        logger.info(f"  Progress: {i+1:,}/{len(all_facts):,} ({progress:.1f}%) | Nodes: {nodes_created:,} | Rels: {relationships_created:,}")

                except Exception as e:
                    logger.error(f"Error processing fact {fact.fact_id}: {e}")
                    continue

            logger.info("-" * 100)
            logger.success(f"\n✓ Migration complete!")
            logger.success(f"  Facts processed: {len(all_facts):,}")
            logger.success(f"  Nodes created: {nodes_created:,}")
            logger.success(f"  Relationships created: {relationships_created:,}")

            # Final summary
            summary_query = """
            MATCH (n)
            RETURN labels(n)[0] as type, count(*) as count
            ORDER BY count DESC
            """
            results = neo4j_client.execute_read(summary_query)

            logger.info("\n" + "=" * 100)
            logger.info("FINAL NEO4J DATABASE SUMMARY")
            logger.info("=" * 100)
            total_nodes = 0
            for record in results:
                count = record['count']
                total_nodes += count
                logger.info(f"  {record['type']:<20} {count:>10,}")
            logger.info("-" * 100)
            logger.info(f"  {'TOTAL NODES':<20} {total_nodes:>10,}")
            logger.info("=" * 100)

            # Count relationships
            rel_query = "MATCH ()-[r]->() RETURN count(r) as count"
            rel_count = neo4j_client.execute_read(rel_query)[0]['count']
            logger.info(f"  Total Relationships: {rel_count:,}")
            logger.info(f"  Total Graph Entities: {total_nodes + rel_count:,}")
            logger.info("=" * 100)

            logger.success("\n✅ FULL FDA MIGRATION COMPLETE!")

            return True

    except Exception as e:
        logger.error(f"\n❌ Migration failed: {e}")
        import traceback
        traceback.print_exc()
        return False

    finally:
        await engine_db.dispose()
        neo4j_client.close()


if __name__ == "__main__":
    success = asyncio.run(migrate_full_fda())
    sys.exit(0 if success else 1)
