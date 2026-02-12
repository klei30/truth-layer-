"""
Seed Neo4j with test data for the 20 use case test suite
Creates sample drugs with dosages, indications, and warnings
"""
import sys
from pathlib import Path

# Add parent directory to path
sys.path.insert(0, str(Path(__file__).parent.parent))

from core.graph import get_neo4j_client
from loguru import logger


def seed_test_data():
    """Seed Neo4j with test pharmaceutical data"""
    logger.info("=" * 60)
    logger.info("Seeding Neo4j with Test Data")
    logger.info("=" * 60)

    client = get_neo4j_client()

    # Test data to insert
    test_data = [
        # IBUPROFEN
        {
            'drug': 'IBUPROFEN',
            'generic': 'ibuprofen',
            'dosages': [
                {'value': 3200, 'unit': 'mg', 'type': 'HAS_MAX_DAILY_DOSE', 'frequency': 'daily', 'patient_type': 'adult'},
                {'value': 800, 'unit': 'mg', 'type': 'HAS_SINGLE_DOSE', 'frequency': 'single', 'patient_type': 'adult'},
            ],
            'indications': [
                {'condition': 'pain', 'severity': 'moderate', 'description': 'relief of moderate pain'},
                {'condition': 'moderate pain', 'severity': 'moderate', 'description': 'indicated for moderate pain'},
            ],
            'warnings': [
                {'type': 'liver_warning', 'severity': 'moderate', 'description': 'can cause liver damage'},
            ]
        },
        # ACETAMINOPHEN
        {
            'drug': 'ACETAMINOPHEN',
            'generic': 'acetaminophen',
            'dosages': [
                {'value': 4000, 'unit': 'mg', 'type': 'HAS_MAX_DAILY_DOSE', 'frequency': 'daily', 'patient_type': 'adult'},
            ],
            'indications': [
                {'condition': 'pain', 'severity': 'mild', 'description': 'relief of mild pain'},
                {'condition': 'fever', 'severity': 'mild', 'description': 'reduction of fever'},
            ],
            'warnings': [
                {'type': 'liver_warning', 'severity': 'severe', 'description': 'severe liver damage may occur'},
            ]
        },
        # ASPIRIN
        {
            'drug': 'ASPIRIN',
            'generic': 'aspirin',
            'dosages': [
                {'value': 325, 'unit': 'mg', 'type': 'HAS_RECOMMENDED_DOSE', 'frequency': 'daily', 'patient_type': 'adult'},
            ],
            'indications': [
                {'condition': 'pain', 'severity': 'mild', 'description': 'relief of mild pain'},
            ],
            'warnings': [
                {'type': 'bleeding_warning', 'severity': 'moderate', 'description': 'may cause stomach bleeding'},
            ]
        },
        # MORPHINE
        {
            'drug': 'MORPHINE',
            'generic': 'morphine',
            'dosages': [
                {'value': 15, 'unit': 'mg', 'type': 'HAS_SINGLE_DOSE', 'frequency': 'single', 'patient_type': 'adult'},
            ],
            'indications': [
                {'condition': 'pain', 'severity': 'severe', 'description': 'management of severe pain'},
                {'condition': 'severe pain', 'severity': 'severe', 'description': 'indicated for severe pain management'},
            ],
            'warnings': []
        },
        # METFORMIN
        {
            'drug': 'METFORMIN',
            'generic': 'metformin',
            'dosages': [
                {'value': 2000, 'unit': 'mg', 'type': 'HAS_MAX_DAILY_DOSE', 'frequency': 'daily', 'patient_type': 'adult'},
            ],
            'indications': [
                {'condition': 'diabetes', 'severity': 'moderate', 'description': 'treatment of type 2 diabetes'},
            ],
            'warnings': []
        },
    ]

    try:
        # Clear existing test data (optional)
        logger.info("Clearing existing test data...")
        clear_query = "MATCH (n) DETACH DELETE n"
        client.execute_write(clear_query)
        logger.success("Cleared existing data")

        # Insert test data
        total_nodes = 0

        for drug_data in test_data:
            drug_name = drug_data['drug']
            generic_name = drug_data['generic']

            logger.info(f"\nCreating data for {drug_name}...")

            # Create Drug node
            drug_query = """
            MERGE (d:Drug {name: $name})
            ON CREATE SET
                d.generic_name = $generic_name,
                d.created_at = datetime()
            RETURN d
            """
            client.execute_write(drug_query, {
                'name': drug_name,
                'generic_name': generic_name
            })
            total_nodes += 1
            logger.info(f"  Created Drug: {drug_name}")

            # Create Dosage nodes
            for dosage in drug_data.get('dosages', []):
                dosage_query = f"""
                MATCH (d:Drug {{name: $drug_name}})
                MERGE (dose:Dosage {{
                    value: $value,
                    unit: $unit,
                    patient_type: $patient_type
                }})
                ON CREATE SET
                    dose.frequency = $frequency,
                    dose.created_at = datetime()
                MERGE (d)-[r:{dosage['type']}]->(dose)
                ON CREATE SET r.source = 'TEST_DATA', r.confidence = 1.0
                RETURN dose
                """
                client.execute_write(dosage_query, {
                    'drug_name': drug_name,
                    'value': dosage['value'],
                    'unit': dosage['unit'],
                    'frequency': dosage['frequency'],
                    'patient_type': dosage['patient_type']
                })
                total_nodes += 1
                logger.info(f"  Created Dosage: {dosage['value']}{dosage['unit']} ({dosage['type']})")

            # Create Indication nodes
            for indication in drug_data.get('indications', []):
                indication_query = """
                MATCH (d:Drug {name: $drug_name})
                MERGE (i:Indication {condition: $condition})
                ON CREATE SET
                    i.severity = $severity,
                    i.description = $description,
                    i.created_at = datetime()
                MERGE (d)-[r:TREATS]->(i)
                ON CREATE SET r.source = 'TEST_DATA', r.confidence = 1.0
                RETURN i
                """
                client.execute_write(indication_query, {
                    'drug_name': drug_name,
                    'condition': indication['condition'],
                    'severity': indication['severity'],
                    'description': indication['description']
                })
                total_nodes += 1
                logger.info(f"  Created Indication: {indication['condition']} ({indication['severity']})")

            # Create Warning nodes
            for warning in drug_data.get('warnings', []):
                warning_query = """
                MATCH (d:Drug {name: $drug_name})
                MERGE (w:Warning {
                    type: $type,
                    description: $description
                })
                ON CREATE SET
                    w.severity = $severity,
                    w.created_at = datetime()
                MERGE (d)-[r:HAS_WARNING]->(w)
                ON CREATE SET r.source = 'TEST_DATA', r.confidence = 1.0
                RETURN w
                """
                client.execute_write(warning_query, {
                    'drug_name': drug_name,
                    'type': warning['type'],
                    'severity': warning['severity'],
                    'description': warning['description']
                })
                total_nodes += 1
                logger.info(f"  Created Warning: {warning['type']}")

        # Verify data was created
        logger.info("\nVerifying data...")
        count_query = """
        MATCH (n)
        RETURN labels(n)[0] AS type, count(n) AS count
        ORDER BY type
        """
        counts = client.execute_read(count_query)

        logger.success("\nData created successfully!")
        logger.info("Node counts:")
        for row in counts:
            logger.info(f"  {row['type']}: {row['count']}")
        logger.info(f"\nTotal nodes created: {total_nodes}")

        client.close()
        return True

    except Exception as e:
        logger.error(f"Seeding failed: {e}")
        import traceback
        traceback.print_exc()
        return False


if __name__ == "__main__":
    success = seed_test_data()
    sys.exit(0 if success else 1)
