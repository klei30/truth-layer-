"""
Migrate ALL FDA drug facts from PostgreSQL to Neo4j
Transforms relational data into graph structure for exact matching
"""
import sys
import asyncio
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


async def migrate_fda_data():
    """Migrate all FDA facts from PostgreSQL to Neo4j"""
    logger.info("=" * 100)
    logger.info("FDA DATA MIGRATION: PostgreSQL → Neo4j")
    logger.info("=" * 100)

    # Setup PostgreSQL connection
    engine_db = create_async_engine(settings.database_url, echo=False)
    async_session = sessionmaker(
        engine_db, class_=AsyncSession, expire_on_commit=False
    )

    # Setup Neo4j connection
    neo4j_client = get_neo4j_client()

    try:
        async with async_session() as session:
            # Get total fact count
            count_query = select(func.count(Fact.id))
            result = await session.execute(count_query)
            total_facts = result.scalar()

            logger.info(f"\nTotal facts in PostgreSQL: {total_facts}")

            if total_facts == 0:
                logger.warning("⚠️  No facts found in PostgreSQL database!")
                logger.warning("⚠️  You need to ingest FDA data first.")
                logger.info("\nTo ingest FDA data, you would typically run:")
                logger.info("  python scripts/ingest_fda_labels.py")
                return False

            # Clear existing Neo4j data
            logger.info("\nClearing existing Neo4j data...")
            clear_query = "MATCH (n) DETACH DELETE n"
            neo4j_client.execute_write(clear_query)
            logger.success("✓ Neo4j database cleared")

            # Create indexes
            logger.info("\nCreating Neo4j indexes...")
            indexes = [
                "CREATE INDEX drug_name_idx IF NOT EXISTS FOR (d:Drug) ON (d.name)",
                "CREATE INDEX drug_generic_idx IF NOT EXISTS FOR (d:Drug) ON (d.generic_name)",
                "CREATE INDEX dosage_value_idx IF NOT EXISTS FOR (dose:Dosage) ON (dose.value)",
                "CREATE INDEX dosage_unit_idx IF NOT EXISTS FOR (dose:Dosage) ON (dose.unit)",
                "CREATE INDEX indication_condition_idx IF NOT EXISTS FOR (i:Indication) ON (i.condition)",
                "CREATE INDEX warning_type_idx IF NOT EXISTS FOR (w:Warning) ON (w.type)",
                "CREATE INDEX contra_condition_idx IF NOT EXISTS FOR (c:Contraindication) ON (c.condition)",
            ]
            for index in indexes:
                neo4j_client.execute_write(index)
            logger.success("✓ Indexes created")

            # Fetch all facts grouped by drug
            logger.info("\nFetching facts from PostgreSQL...")
            query = select(Fact).order_by(Fact.drug_name, Fact.category)
            result = await session.execute(query)
            facts = result.scalars().all()

            logger.info(f"✓ Fetched {len(facts)} facts")

            # Group facts by drug
            drugs = {}
            for fact in facts:
                drug_name = (fact.drug_name or "UNKNOWN").strip().upper()
                if drug_name not in drugs:
                    drugs[drug_name] = {
                        'dosages': [],
                        'indications': [],
                        'warnings': [],
                        'contraindications': []
                    }

                category = fact.category.lower() if fact.category else 'unknown'

                if category == 'dosage' or category == 'dosages':
                    drugs[drug_name]['dosages'].append(fact)
                elif category == 'indication' or category == 'indications':
                    drugs[drug_name]['indications'].append(fact)
                elif category == 'warning' or category == 'warnings':
                    drugs[drug_name]['warnings'].append(fact)
                elif category == 'contraindication' or category == 'contraindications':
                    drugs[drug_name]['contraindications'].append(fact)

            logger.info(f"\n✓ Grouped into {len(drugs)} drugs")

            # Migrate each drug to Neo4j
            logger.info("\nMigrating drugs to Neo4j...")
            logger.info("-" * 100)

            migrated_count = 0
            for drug_name, drug_data in drugs.items():
                try:
                    # Create drug node
                    drug_query = """
                    MERGE (d:Drug {name: $name, generic_name: $generic})
                    RETURN d
                    """
                    neo4j_client.execute_write(drug_query, {
                        'name': drug_name,
                        'generic': drug_name.lower()
                    })

                    # Insert dosages
                    for fact in drug_data['dosages']:
                        # Extract dosage information
                        value = fact.max_daily_mg or fact.tablet_strength_mg
                        unit = 'mg'

                        if value:
                            dosage_query = """
                            MATCH (d:Drug {generic_name: $drug})
                            MERGE (dose:Dosage {
                                value: $value,
                                unit: $unit,
                                frequency: $frequency,
                                patient_type: $patient_type
                            })
                            MERGE (d)-[:HAS_MAX_DAILY_DOSE]->(dose)
                            RETURN dose
                            """
                            neo4j_client.execute_write(dosage_query, {
                                'drug': drug_name.lower(),
                                'value': float(value),
                                'unit': unit,
                                'frequency': 'daily',
                                'patient_type': 'adult'
                            })

                    # Insert indications
                    for fact in drug_data['indications']:
                        # Extract condition from statement
                        statement = fact.statement.lower()
                        condition = "general"  # Default

                        # Try to extract condition
                        if "pain" in statement:
                            condition = "pain"
                        elif "fever" in statement:
                            condition = "fever"
                        elif "inflammation" in statement:
                            condition = "inflammation"
                        elif "diabetes" in statement:
                            condition = "diabetes"
                        elif "hypertension" in statement or "blood pressure" in statement:
                            condition = "hypertension"

                        indication_query = """
                        MATCH (d:Drug {generic_name: $drug})
                        MERGE (i:Indication {
                            condition: $condition,
                            severity: $severity,
                            description: $description
                        })
                        MERGE (d)-[:TREATS]->(i)
                        RETURN i
                        """
                        neo4j_client.execute_write(indication_query, {
                            'drug': drug_name.lower(),
                            'condition': condition,
                            'severity': 'moderate',
                            'description': fact.statement[:200]  # Truncate long descriptions
                        })

                    # Insert warnings
                    for fact in drug_data['warnings']:
                        statement = fact.statement.lower()
                        warning_type = "general_warning"

                        # Classify warning type
                        if "liver" in statement or "hepat" in statement:
                            warning_type = "liver_warning"
                        elif "kidney" in statement or "renal" in statement:
                            warning_type = "kidney_warning"
                        elif "heart" in statement or "cardiac" in statement:
                            warning_type = "cardiovascular_warning"
                        elif "bleed" in statement:
                            warning_type = "bleeding_warning"
                        elif "respirat" in statement:
                            warning_type = "respiratory_warning"

                        warning_query = """
                        MATCH (d:Drug {generic_name: $drug})
                        MERGE (w:Warning {
                            type: $type,
                            severity: $severity,
                            description: $description
                        })
                        MERGE (d)-[:HAS_WARNING]->(w)
                        RETURN w
                        """
                        neo4j_client.execute_write(warning_query, {
                            'drug': drug_name.lower(),
                            'type': warning_type,
                            'severity': 'moderate',
                            'description': fact.statement[:200]
                        })

                    # Insert contraindications
                    for fact in drug_data['contraindications']:
                        statement = fact.statement.lower()
                        condition = "general"

                        # Extract contraindication condition
                        if "pregnan" in statement:
                            condition = "pregnancy"
                        elif "child" in statement or "pediatric" in statement:
                            condition = "children"
                        elif "liver" in statement:
                            condition = "liver disease"
                        elif "kidney" in statement or "renal" in statement:
                            condition = "kidney disease"

                        contra_query = """
                        MATCH (d:Drug {generic_name: $drug})
                        MERGE (c:Contraindication {
                            condition: $condition,
                            severity: $severity,
                            description: $description
                        })
                        MERGE (d)-[:HAS_CONTRAINDICATION]->(c)
                        RETURN c
                        """
                        neo4j_client.execute_write(contra_query, {
                            'drug': drug_name.lower(),
                            'condition': condition,
                            'severity': 'high',
                            'description': fact.statement[:200]
                        })

                    migrated_count += 1

                    # Progress update every 10 drugs
                    if migrated_count % 10 == 0:
                        progress = (migrated_count / len(drugs)) * 100
                        logger.info(f"  Progress: {migrated_count}/{len(drugs)} drugs ({progress:.1f}%)")

                except Exception as e:
                    logger.error(f"  Error migrating {drug_name}: {e}")
                    continue

            logger.info("-" * 100)
            logger.success(f"\n✓ Migration complete: {migrated_count}/{len(drugs)} drugs migrated")

            # Print summary
            summary_query = """
            MATCH (d:Drug)
            OPTIONAL MATCH (d)-[:HAS_MAX_DAILY_DOSE]->(dose:Dosage)
            OPTIONAL MATCH (d)-[:TREATS]->(i:Indication)
            OPTIONAL MATCH (d)-[:HAS_WARNING]->(w:Warning)
            OPTIONAL MATCH (d)-[:HAS_CONTRAINDICATION]->(c:Contraindication)
            RETURN d.name as drug,
                   count(DISTINCT dose) as dosages,
                   count(DISTINCT i) as indications,
                   count(DISTINCT w) as warnings,
                   count(DISTINCT c) as contraindications
            ORDER BY drug
            LIMIT 20
            """
            results = neo4j_client.execute_read(summary_query)

            logger.info("\nNeo4j Database Summary (first 20 drugs):")
            logger.info("-" * 100)
            logger.info(f"{'Drug':<30} | {'Dosages':>8} | {'Indications':>12} | {'Warnings':>8} | {'Contraindications':>18}")
            logger.info("-" * 100)
            for record in results:
                logger.info(
                    f"{record['drug']:<30} | {record['dosages']:>8} | {record['indications']:>12} | "
                    f"{record['warnings']:>8} | {record['contraindications']:>18}"
                )
            logger.info("-" * 100)

            # Get total counts
            total_query = """
            MATCH (d:Drug)
            OPTIONAL MATCH (d)-[:HAS_MAX_DAILY_DOSE]->(dose:Dosage)
            OPTIONAL MATCH (d)-[:TREATS]->(i:Indication)
            OPTIONAL MATCH (d)-[:HAS_WARNING]->(w:Warning)
            OPTIONAL MATCH (d)-[:HAS_CONTRAINDICATION]->(c:Contraindication)
            RETURN count(DISTINCT d) as total_drugs,
                   count(DISTINCT dose) as total_dosages,
                   count(DISTINCT i) as total_indications,
                   count(DISTINCT w) as total_warnings,
                   count(DISTINCT c) as total_contraindications
            """
            totals = neo4j_client.execute_read(total_query)[0]

            logger.info("\nOverall Totals:")
            logger.info(f"  Drugs: {totals['total_drugs']}")
            logger.info(f"  Dosages: {totals['total_dosages']}")
            logger.info(f"  Indications: {totals['total_indications']}")
            logger.info(f"  Warnings: {totals['total_warnings']}")
            logger.info(f"  Contraindications: {totals['total_contraindications']}")

            logger.success("\n" + "=" * 100)
            logger.success("✅ FDA DATA MIGRATION COMPLETE!")
            logger.success("=" * 100)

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
    success = asyncio.run(migrate_fda_data())
    sys.exit(0 if success else 1)
