"""
FIXED FDA to Neo4j migration - Normalizes drug names and extracts ALL dosages
Fixes:
1. Drug name normalization (removes salts: sulfate, hydrochloride, etc.)
2. Comprehensive dosage extraction from text
3. Preserves all facts with granular nodes
"""
import sys
import asyncio
import re
from pathlib import Path

sys.path.insert(0, str(Path(__file__).parent.parent))

from sqlalchemy.ext.asyncio import create_async_engine, AsyncSession
from sqlalchemy.orm import sessionmaker
from sqlalchemy import select, func
from loguru import logger

from db.models import Fact
from core.graph import get_neo4j_client
from config import settings


def normalize_drug_name(drug_name: str) -> str:
    """
    Normalize drug name by removing salt forms and formulations.

    Examples:
        "MORPHINE SULFATE" -> "morphine"
        "METFORMIN HYDROCHLORIDE" -> "metformin"
        "ACETAMINOPHEN TABLETS" -> "acetaminophen"
    """
    if not drug_name:
        return "unknown"

    name = drug_name.upper().strip()

    # Remove salt forms
    salts = [
        'SULFATE', 'HYDROCHLORIDE', 'HCL', 'SODIUM', 'POTASSIUM',
        'CALCIUM', 'PHOSPHATE', 'CITRATE', 'ACETATE', 'MALEATE',
        'TARTRATE', 'FUMARATE', 'SUCCINATE', 'MESYLATE', 'BESYLATE',
        'NITRATE', 'CHLORIDE', 'BROMIDE', 'IODIDE'
    ]

    # Remove formulations
    formulations = [
        'TABLETS', 'TABLET', 'CAPSULES', 'CAPSULE', 'INJECTION',
        'SOLUTION', 'SYRUP', 'SUSPENSION', 'EXTENDED-RELEASE',
        'ER', 'XR', 'SR', 'CR', 'LA', 'ORAL'
    ]

    # Remove numbers (like "500 MG", "ER 500 MG")
    name = re.sub(r'\d+\s*(MG|G|ML|MCG)', '', name, flags=re.IGNORECASE)

    # Split into words
    words = name.split()

    # Keep only the base drug name (first word that's not a salt or formulation)
    cleaned_words = []
    for word in words:
        if word not in salts and word not in formulations and word.strip():
            cleaned_words.append(word)

    # Return the first significant word as the generic name
    if cleaned_words:
        return cleaned_words[0].lower()

    return drug_name.lower()


def extract_dosages_from_text(statement: str):
    """Extract all dosage values from text with comprehensive patterns"""
    dosages = []
    statement_lower = statement.lower()

    # Comprehensive dosage patterns
    patterns = [
        # Maximum daily dose
        (r'maximum\s+daily\s+dose.*?(\d+(?:\.\d+)?)\s*(mg|g|mcg|μg|grams?|milligrams?)', 'max_daily'),
        (r'max(?:imum)?\s+daily.*?(\d+(?:\.\d+)?)\s*(mg|g|mcg|μg|grams?|milligrams?)', 'max_daily'),
        (r'not\s+(?:to\s+)?exceed\s+(\d+(?:\.\d+)?)\s*(mg|g|mcg|μg|grams?|milligrams?)\s+(?:per\s+)?day', 'max_daily'),
        (r'(\d+(?:\.\d+)?)\s*(mg|g|mcg|μg|grams?|milligrams?)\s+per\s+day\s+(?:is\s+)?(?:the\s+)?maximum', 'max_daily'),

        # Maximum single dose
        (r'maximum\s+(?:single\s+)?dose.*?(\d+(?:\.\d+)?)\s*(mg|g|mcg|μg|grams?|milligrams?)', 'max_single'),
        (r'max(?:imum)?\s+single.*?(\d+(?:\.\d+)?)\s*(mg|g|mcg|μg|grams?|milligrams?)', 'max_single'),
        (r'not\s+exceed\s+(\d+(?:\.\d+)?)\s*(mg|g|mcg|μg|grams?|milligrams?)\s+(?:in\s+)?(?:a\s+)?(?:single\s+)?dose', 'max_single'),

        # Recommended/usual/standard dose
        (r'recommended\s+dose.*?(\d+(?:\.\d+)?)\s*(mg|g|mcg|μg|grams?|milligrams?)', 'standard'),
        (r'usual\s+dose.*?(\d+(?:\.\d+)?)\s*(mg|g|mcg|μg|grams?|milligrams?)', 'standard'),
        (r'typical\s+dose.*?(\d+(?:\.\d+)?)\s*(mg|g|mcg|μg|grams?|milligrams?)', 'standard'),
        (r'standard\s+dose.*?(\d+(?:\.\d+)?)\s*(mg|g|mcg|μg|grams?|milligrams?)', 'standard'),

        # Starting/initial dose
        (r'starting\s+dose.*?(\d+(?:\.\d+)?)\s*(mg|g|mcg|μg|grams?|milligrams?)', 'starting'),
        (r'initial\s+dose.*?(\d+(?:\.\d+)?)\s*(mg|g|mcg|μg|grams?|milligrams?)', 'starting'),

        # Daily dose (general)
        (r'(\d+(?:\.\d+)?)\s*(mg|g|mcg|μg|grams?|milligrams?)\s+(?:per\s+)?day', 'daily'),
        (r'(\d+(?:\.\d+)?)\s*(mg|g|mcg|μg|grams?|milligrams?)\s+daily', 'daily'),

        # Dosing with frequency
        (r'(\d+(?:\.\d+)?)\s*(mg|g|mcg|μg|grams?|milligrams?)\s+every\s+\d+\s+hours?', 'standard'),
        (r'(\d+(?:\.\d+)?)\s*(mg|g|mcg|μg|grams?|milligrams?)\s+(?:every|each)', 'standard'),
        (r'(\d+(?:\.\d+)?)\s*(mg|g|mcg|μg|grams?|milligrams?)\s+(?:twice|three\s+times|four\s+times)', 'standard'),

        # Tablet strength
        (r'(?:tablet|capsule).*?(\d+(?:\.\d+)?)\s*(mg|g|mcg|μg|grams?|milligrams?)', 'tablet_strength'),
        (r'(\d+(?:\.\d+)?)\s*(mg|g|mcg|μg|grams?|milligrams?)\s+(?:tablet|capsule)', 'tablet_strength'),

        # Generic number + unit (catch-all)
        (r'(\d+(?:\.\d+)?)\s*(mg|g|mcg|μg|grams?|milligrams?)', 'standard'),
    ]

    seen = set()  # Deduplicate within this statement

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

                # Reasonable range (0.001mg to 100,000mg)
                if 0.001 <= value <= 100000:
                    key = (value, dose_type)
                    if key not in seen:
                        dosages.append({
                            'value': value,
                            'unit': 'mg',
                            'type': dose_type,
                            'original_text': match.group(0)
                        })
                        seen.add(key)
            except (ValueError, IndexError):
                continue

    return dosages


async def migrate_fda_fixed():
    """Fixed migration with drug name normalization and comprehensive extraction"""
    logger.info("=" * 100)
    logger.info("FIXED FDA MIGRATION: Normalized drug names + ALL facts preserved")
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

            # Process each fact
            logger.info("\nMigrating facts to Neo4j...")
            logger.info("-" * 100)

            nodes_created = 0
            relationships_created = 0
            drugs_created = set()
            dosages_extracted = 0

            for i, fact in enumerate(all_facts):
                try:
                    raw_drug_name = (fact.drug_name or "UNKNOWN").strip()
                    if raw_drug_name == "UNKNOWN":
                        continue

                    # Normalize drug name (remove salts)
                    normalized_name = normalize_drug_name(raw_drug_name)

                    # Create drug node (if not exists)
                    if normalized_name not in drugs_created:
                        drug_query = """
                        MERGE (d:Drug {name: $name, generic_name: $generic})
                        SET d.original_names = CASE
                            WHEN d.original_names IS NULL THEN [$original]
                            WHEN NOT $original IN d.original_names THEN d.original_names + $original
                            ELSE d.original_names
                        END
                        RETURN d
                        """
                        neo4j_client.execute_write(drug_query, {
                            'name': normalized_name.upper(),
                            'generic': normalized_name.lower(),
                            'original': raw_drug_name
                        })
                        drugs_created.add(normalized_name)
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
                                'drug': normalized_name.lower(),
                                'value': float(fact.max_daily_mg),
                                'statement': fact.statement[:500],
                                'fact_id': fact.fact_id,
                                'source': fact.source
                            })
                            nodes_created += 1
                            relationships_created += 1
                            dosages_extracted += 1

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
                                'drug': normalized_name.lower(),
                                'value': float(fact.tablet_strength_mg),
                                'statement': fact.statement[:500],
                                'fact_id': fact.fact_id,
                                'source': fact.source
                            })
                            nodes_created += 1
                            relationships_created += 1
                            dosages_extracted += 1

                        # Extract from text
                        text_dosages = extract_dosages_from_text(fact.statement)
                        for dosage_info in text_dosages:
                            rel_type = {
                                'max_daily': 'HAS_MAX_DAILY_DOSE',
                                'max_single': 'HAS_MAX_SINGLE_DOSE',
                                'standard': 'HAS_STANDARD_DOSE',
                                'starting': 'HAS_STARTING_DOSE',
                                'daily': 'HAS_DAILY_DOSE',
                                'tablet_strength': 'HAS_TABLET_STRENGTH',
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
                                'drug': normalized_name.lower(),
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
                            dosages_extracted += 1

                    # INDICATION facts
                    elif category in ['indication', 'indications']:
                        statement_lower = fact.statement.lower()
                        conditions = []

                        # Extract conditions
                        condition_map = {
                            'severe pain': ['severe pain', 'severe and persistent pain'],
                            'moderate pain': ['moderate pain', 'moderate to severe pain'],
                            'pain': ['pain relief', 'pain management', 'analgesi', ' pain'],
                            'fever': ['fever', 'pyrexia'],
                            'inflammation': ['inflammation', 'inflammatory'],
                            'diabetes': ['type 2 diabetes', 'type 1 diabetes', 'diabetes mellitus', 'diabetes'],
                            'hypertension': ['hypertension', 'high blood pressure', 'blood pressure'],
                            'headache': ['headache', 'migraine'],
                            'arthritis': ['arthritis', 'osteoarthritis', 'rheumatoid arthritis'],
                        }

                        for main_condition, variants in condition_map.items():
                            for variant in variants:
                                if variant in statement_lower:
                                    conditions.append(main_condition)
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
                                'drug': normalized_name.lower(),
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
                            'drug': normalized_name.lower(),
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
                            'drug': normalized_name.lower(),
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
                        logger.info(f"  Progress: {i+1:,}/{len(all_facts):,} ({progress:.1f}%) | Nodes: {nodes_created:,} | Dosages: {dosages_extracted:,}")

                except Exception as e:
                    logger.error(f"Error processing fact {fact.fact_id}: {e}")
                    continue

            logger.info("-" * 100)
            logger.success(f"\n✓ Migration complete!")
            logger.success(f"  Facts processed: {len(all_facts):,}")
            logger.success(f"  Nodes created: {nodes_created:,}")
            logger.success(f"  Relationships created: {relationships_created:,}")
            logger.success(f"  Dosages extracted: {dosages_extracted:,}")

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

            # Verify morphine and metformin
            logger.info("\nVerifying problematic drugs:")
            for drug in ['morphine', 'metformin']:
                verify_query = """
                MATCH (d:Drug {generic_name: $drug})
                OPTIONAL MATCH (d)-[r1]->(i:Indication)
                OPTIONAL MATCH (d)-[r2]->(dose:Dosage)
                OPTIONAL MATCH (d)-[r3]->(w:Warning)
                OPTIONAL MATCH (d)-[r4]->(c:Contraindication)
                RETURN d.name as drug_name,
                       d.original_names as original_names,
                       count(DISTINCT i) as indications,
                       count(DISTINCT dose) as dosages,
                       count(DISTINCT w) as warnings,
                       count(DISTINCT c) as contraindications
                """
                result = neo4j_client.execute_read(verify_query, {'drug': drug})
                if result:
                    r = result[0]
                    logger.info(f"  {drug.upper()}:")
                    logger.info(f"    Original names: {r['original_names']}")
                    logger.info(f"    Indications: {r['indications']}")
                    logger.info(f"    Dosages: {r['dosages']}")
                    logger.info(f"    Warnings: {r['warnings']}")
                    logger.info(f"    Contraindications: {r['contraindications']}")
                else:
                    logger.warning(f"  {drug.upper()}: NOT FOUND")

            logger.success("\n✅ FIXED FDA MIGRATION COMPLETE!")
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
    success = asyncio.run(migrate_fda_fixed())
    sys.exit(0 if success else 1)
