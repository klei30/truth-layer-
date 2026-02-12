"""
Improved FDA to Neo4j migration with better dosage extraction from text
Parses dosage values from statement text using regex patterns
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


def extract_dosage_from_text(statement: str):
    """
    Extract dosage information from text using regex patterns.
    Returns list of (value, unit, type) tuples
    """
    dosages = []
    statement_lower = statement.lower()

    # Patterns for dosage extraction
    patterns = [
        # "maximum daily dose is 3200 mg"
        (r'maximum\s+daily\s+dose.*?(\d+(?:\.\d+)?)\s*(mg|g|mcg|μg)', 'HAS_MAX_DAILY_DOSE'),
        # "max daily dose: 4000mg"
        (r'max\s+daily\s+dose.*?(\d+(?:\.\d+)?)\s*(mg|g|mcg|μg)', 'HAS_MAX_DAILY_DOSE'),
        # "not exceed 3200 mg per day"
        (r'not\s+exceed\s+(\d+(?:\.\d+)?)\s*(mg|g|mcg|μg)\s+per\s+day', 'HAS_MAX_DAILY_DOSE'),
        # "maximum dose is 800 mg"
        (r'maximum\s+(?:single\s+)?dose.*?(\d+(?:\.\d+)?)\s*(mg|g|mcg|μg)', 'HAS_MAX_SINGLE_DOSE'),
        # "usual dose is 500mg"
        (r'usual\s+dose.*?(\d+(?:\.\d+)?)\s*(mg|g|mcg|μg)', 'HAS_STANDARD_DOSE'),
        # "recommended dose: 200mg"
        (r'recommended\s+dose.*?(\d+(?:\.\d+)?)\s*(mg|g|mcg|μg)', 'HAS_STANDARD_DOSE'),
        # "starting dose of 250mg"
        (r'starting\s+dose.*?(\d+(?:\.\d+)?)\s*(mg|g|mcg|μg)', 'HAS_STARTING_DOSE'),
        # "initial dose: 500mg"
        (r'initial\s+dose.*?(\d+(?:\.\d+)?)\s*(mg|g|mcg|μg)', 'HAS_STARTING_DOSE'),
        # "3200mg daily"
        (r'(\d+(?:\.\d+)?)\s*(mg|g|mcg|μg)\s+(?:per\s+)?daily', 'HAS_MAX_DAILY_DOSE'),
        # "500mg every 6 hours"
        (r'(\d+(?:\.\d+)?)\s*(mg|g|mcg|μg)\s+every', 'HAS_STANDARD_DOSE'),
        # Generic number + unit (less specific)
        (r'(\d+(?:\.\d+)?)\s*(mg|g|mcg|μg)', 'HAS_STANDARD_DOSE'),
    ]

    for pattern, dose_type in patterns:
        matches = re.finditer(pattern, statement_lower)
        for match in matches:
            try:
                value = float(match.group(1))
                unit = match.group(2)

                # Convert to mg
                if unit == 'g':
                    value = value * 1000
                    unit = 'mg'
                elif unit in ['mcg', 'μg']:
                    value = value / 1000
                    unit = 'mg'

                # Only reasonable dosage values (0.001mg to 100,000mg)
                if 0.001 <= value <= 100000:
                    dosages.append((value, 'mg', dose_type))
            except (ValueError, IndexError):
                continue

    return dosages


async def migrate_fda_improved():
    """Improved migration with text-based dosage extraction"""
    logger.info("=" * 100)
    logger.info("IMPROVED FDA MIGRATION: PostgreSQL → Neo4j (with text parsing)")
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

            logger.info(f"\nTotal facts in PostgreSQL: {total_facts:,}")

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

            logger.info(f"✓ Fetched {len(facts):,} facts")

            # Group facts by drug
            drugs = {}
            for fact in facts:
                drug_name = (fact.drug_name or "UNKNOWN").strip().upper()
                if drug_name == "UNKNOWN":
                    continue

                if drug_name not in drugs:
                    drugs[drug_name] = {
                        'dosages': [],
                        'indications': [],
                        'warnings': [],
                        'contraindications': []
                    }

                category = fact.category.lower() if fact.category else 'unknown'

                if category in ['dosage', 'dosages']:
                    drugs[drug_name]['dosages'].append(fact)
                elif category in ['indication', 'indications']:
                    drugs[drug_name]['indications'].append(fact)
                elif category in ['warning', 'warnings']:
                    drugs[drug_name]['warnings'].append(fact)
                elif category in ['contraindication', 'contraindications']:
                    drugs[drug_name]['contraindications'].append(fact)

            logger.info(f"\n✓ Grouped into {len(drugs):,} drugs")

            # Migrate each drug to Neo4j
            logger.info("\nMigrating drugs to Neo4j with improved dosage extraction...")
            logger.info("-" * 100)

            migrated_count = 0
            total_dosages_extracted = 0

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

                    # Extract dosages from text statements
                    dosage_set = set()  # Avoid duplicates

                    for fact in drug_data['dosages']:
                        # Try structured fields first
                        if fact.max_daily_mg:
                            dosage_set.add((float(fact.max_daily_mg), 'mg', 'HAS_MAX_DAILY_DOSE'))
                        if fact.tablet_strength_mg:
                            dosage_set.add((float(fact.tablet_strength_mg), 'mg', 'HAS_STANDARD_DOSE'))

                        # Extract from text
                        text_dosages = extract_dosage_from_text(fact.statement)
                        for dosage in text_dosages:
                            dosage_set.add(dosage)

                    # Insert unique dosages
                    for value, unit, dose_type in dosage_set:
                        dosage_query = f"""
                        MATCH (d:Drug {{generic_name: $drug}})
                        MERGE (dose:Dosage {{
                            value: $value,
                            unit: $unit,
                            frequency: $frequency,
                            patient_type: $patient_type
                        }})
                        MERGE (d)-[:{dose_type}]->(dose)
                        RETURN dose
                        """
                        neo4j_client.execute_write(dosage_query, {
                            'drug': drug_name.lower(),
                            'value': value,
                            'unit': unit,
                            'frequency': 'daily' if 'DAILY' in dose_type else 'single',
                            'patient_type': 'adult'
                        })
                        total_dosages_extracted += 1

                    # Insert indications (same as before)
                    for fact in drug_data['indications']:
                        statement = fact.statement.lower()

                        # Extract conditions more intelligently
                        conditions = []
                        if "pain" in statement:
                            if "severe" in statement:
                                conditions.append(("severe pain", "severe"))
                            elif "moderate" in statement:
                                conditions.append(("moderate pain", "moderate"))
                            elif "mild" in statement:
                                conditions.append(("mild pain", "mild"))
                            else:
                                conditions.append(("pain", "moderate"))
                        if "fever" in statement:
                            conditions.append(("fever", "mild"))
                        if "inflammation" in statement or "inflammatory" in statement:
                            conditions.append(("inflammation", "moderate"))
                        if "diabetes" in statement:
                            conditions.append(("diabetes", "moderate"))
                        if "hypertension" in statement or "blood pressure" in statement:
                            conditions.append(("hypertension", "moderate"))
                        if "headache" in statement:
                            conditions.append(("headache", "mild"))
                        if "arthritis" in statement:
                            conditions.append(("arthritis", "moderate"))

                        if not conditions:
                            conditions.append(("general", "moderate"))

                        for condition, severity in conditions:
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
                                'severity': severity,
                                'description': fact.statement[:200]
                            })

                    # Insert warnings (improved classification)
                    for fact in drug_data['warnings']:
                        statement = fact.statement.lower()
                        warning_type = "general_warning"
                        severity = "moderate"

                        # Classify warning type and severity
                        if "liver" in statement or "hepat" in statement:
                            warning_type = "liver_warning"
                            severity = "severe" if "damage" in statement or "failure" in statement else "moderate"
                        elif "kidney" in statement or "renal" in statement:
                            warning_type = "kidney_warning"
                            severity = "moderate"
                        elif "heart" in statement or "cardiac" in statement or "cardiovascular" in statement:
                            warning_type = "cardiovascular_warning"
                            severity = "moderate"
                        elif "bleed" in statement or "hemorrhag" in statement:
                            warning_type = "bleeding_warning"
                            severity = "moderate"
                        elif "respirat" in statement or "breathing" in statement:
                            warning_type = "respiratory_warning"
                            severity = "severe"
                        elif "gi " in statement or "gastrointestinal" in statement or "stomach" in statement:
                            warning_type = "gi_warning"
                            severity = "moderate"
                        elif "addict" in statement or "dependen" in statement:
                            warning_type = "addiction_warning"
                            severity = "high"
                        elif "overdose" in statement:
                            warning_type = "overdose_warning"
                            severity = "severe"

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
                            'severity': severity,
                            'description': fact.statement[:200]
                        })

                    # Insert contraindications (same as before)
                    for fact in drug_data['contraindications']:
                        statement = fact.statement.lower()
                        condition = "general"
                        severity = "high"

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
                            'severity': severity,
                            'description': fact.statement[:200]
                        })

                    migrated_count += 1

                    # Progress update every 100 drugs
                    if migrated_count % 100 == 0:
                        progress = (migrated_count / len(drugs)) * 100
                        logger.info(f"  Progress: {migrated_count:,}/{len(drugs):,} drugs ({progress:.1f}%) | Dosages: {total_dosages_extracted:,}")

                except Exception as e:
                    logger.error(f"  Error migrating {drug_name}: {e}")
                    continue

            logger.info("-" * 100)
            logger.success(f"\n✓ Migration complete: {migrated_count:,}/{len(drugs):,} drugs migrated")
            logger.success(f"✓ Total dosages extracted: {total_dosages_extracted:,}")

            # Print summary
            summary_query = """
            MATCH (d:Drug)
            OPTIONAL MATCH (d)-[r:HAS_MAX_DAILY_DOSE|HAS_STANDARD_DOSE|HAS_MAX_SINGLE_DOSE|HAS_STARTING_DOSE]->(dose:Dosage)
            OPTIONAL MATCH (d)-[:TREATS]->(i:Indication)
            OPTIONAL MATCH (d)-[:HAS_WARNING]->(w:Warning)
            OPTIONAL MATCH (d)-[:HAS_CONTRAINDICATION]->(c:Contraindication)
            RETURN count(DISTINCT d) as drugs,
                   count(DISTINCT dose) as dosages,
                   count(DISTINCT i) as indications,
                   count(DISTINCT w) as warnings,
                   count(DISTINCT c) as contraindications
            """
            totals = neo4j_client.execute_read(summary_query)[0]

            logger.info("\n" + "=" * 100)
            logger.info("FINAL NEO4J DATABASE SUMMARY")
            logger.info("=" * 100)
            logger.info(f"  Drugs:              {totals['drugs']:,}")
            logger.info(f"  Dosages:            {totals['dosages']:,}")
            logger.info(f"  Indications:        {totals['indications']:,}")
            logger.info(f"  Warnings:           {totals['warnings']:,}")
            logger.info(f"  Contraindications:  {totals['contraindications']:,}")
            logger.info("=" * 100)

            logger.success("\n✅ IMPROVED FDA MIGRATION COMPLETE!")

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
    success = asyncio.run(migrate_fda_improved())
    sys.exit(0 if success else 1)
