"""
Seed Neo4j with comprehensive pharmaceutical data for 300 test suite
Covers all dosages, indications, and warnings expected by the tests
"""
import sys
from pathlib import Path

# Add parent directory to path
sys.path.insert(0, str(Path(__file__).parent.parent))

from core.graph import get_neo4j_client
from loguru import logger


def seed_comprehensive_data():
    """Seed Neo4j with comprehensive pharmaceutical data"""
    logger.info("=" * 80)
    logger.info("Seeding Neo4j with Comprehensive Pharmaceutical Data")
    logger.info("=" * 80)

    client = get_neo4j_client()

    # Comprehensive pharmaceutical data
    comprehensive_data = [
        # ===================================================================
        # IBUPROFEN - Complete data
        # ===================================================================
        {
            'drug': 'IBUPROFEN',
            'generic': 'ibuprofen',
            'dosages': [
                # Standard dosages
                {'value': 200, 'unit': 'mg', 'type': 'HAS_STANDARD_DOSE', 'frequency': 'single', 'patient_type': 'adult'},
                {'value': 400, 'unit': 'mg', 'type': 'HAS_STANDARD_DOSE', 'frequency': 'single', 'patient_type': 'adult'},
                {'value': 600, 'unit': 'mg', 'type': 'HAS_STANDARD_DOSE', 'frequency': 'single', 'patient_type': 'adult'},
                {'value': 800, 'unit': 'mg', 'type': 'HAS_MAX_SINGLE_DOSE', 'frequency': 'single', 'patient_type': 'adult'},
                {'value': 3200, 'unit': 'mg', 'type': 'HAS_MAX_DAILY_DOSE', 'frequency': 'daily', 'patient_type': 'adult'},
                {'value': 2400, 'unit': 'mg', 'type': 'HAS_MAX_DAILY_DOSE', 'frequency': 'daily', 'patient_type': 'adult', 'condition': 'arthritis'},
                # Pediatric
                {'value': 100, 'unit': 'mg', 'type': 'HAS_PEDIATRIC_DOSE', 'frequency': 'single', 'patient_type': 'child'},
                {'value': 10, 'unit': 'mg/kg', 'type': 'HAS_PEDIATRIC_DOSE', 'frequency': 'single', 'patient_type': 'child'},
                {'value': 50, 'unit': 'mg/kg', 'type': 'HAS_MAX_PEDIATRIC_DOSE', 'frequency': 'daily', 'patient_type': 'child'},
                # Liquid forms
                {'value': 100, 'unit': 'mg/5mL', 'type': 'HAS_LIQUID_CONCENTRATION', 'frequency': 'single', 'patient_type': 'child'},
            ],
            'indications': [
                {'condition': 'pain', 'severity': 'moderate', 'description': 'relief of moderate pain'},
                {'condition': 'moderate pain', 'severity': 'moderate', 'description': 'indicated for moderate pain'},
                {'condition': 'fever', 'severity': 'mild', 'description': 'reduction of fever'},
                {'condition': 'inflammation', 'severity': 'moderate', 'description': 'anti-inflammatory'},
                {'condition': 'headache', 'severity': 'mild', 'description': 'headache relief'},
                {'condition': 'arthritis', 'severity': 'moderate', 'description': 'arthritis treatment'},
                {'condition': 'dental pain', 'severity': 'moderate', 'description': 'dental pain relief'},
                {'condition': 'menstrual pain', 'severity': 'moderate', 'description': 'menstrual cramp relief'},
                {'condition': 'back pain', 'severity': 'moderate', 'description': 'back pain relief'},
                {'condition': 'muscle pain', 'severity': 'moderate', 'description': 'muscle ache relief'},
                {'condition': 'joint pain', 'severity': 'moderate', 'description': 'joint pain relief'},
                {'condition': 'sports injuries', 'severity': 'moderate', 'description': 'sports injury treatment'},
                {'condition': 'swelling', 'severity': 'moderate', 'description': 'reduces swelling'},
            ],
            'warnings': [
                {'type': 'liver_warning', 'severity': 'moderate', 'description': 'can cause liver damage'},
                {'type': 'kidney_warning', 'severity': 'moderate', 'description': 'may affect kidney function'},
                {'type': 'cardiovascular_warning', 'severity': 'moderate', 'description': 'increases cardiovascular risk'},
                {'type': 'gi_warning', 'severity': 'moderate', 'description': 'can cause stomach bleeding'},
                {'type': 'asthma_warning', 'severity': 'moderate', 'description': 'may worsen asthma'},
            ],
            'contraindications': [
                {'condition': 'pregnancy third trimester', 'severity': 'high', 'description': 'contraindicated in third trimester'},
                {'condition': 'peptic ulcer', 'severity': 'high', 'description': 'contraindicated with active peptic ulcer'},
                {'condition': 'aspirin allergy', 'severity': 'high', 'description': 'contraindicated with aspirin allergy'},
                {'condition': 'heart failure', 'severity': 'high', 'description': 'contraindicated with severe heart failure'},
            ]
        },

        # ===================================================================
        # ACETAMINOPHEN - Complete data
        # ===================================================================
        {
            'drug': 'ACETAMINOPHEN',
            'generic': 'acetaminophen',
            'dosages': [
                {'value': 325, 'unit': 'mg', 'type': 'HAS_STANDARD_DOSE', 'frequency': 'single', 'patient_type': 'adult'},
                {'value': 500, 'unit': 'mg', 'type': 'HAS_STANDARD_DOSE', 'frequency': 'single', 'patient_type': 'adult'},
                {'value': 650, 'unit': 'mg', 'type': 'HAS_STANDARD_DOSE', 'frequency': 'single', 'patient_type': 'adult'},
                {'value': 1000, 'unit': 'mg', 'type': 'HAS_MAX_SINGLE_DOSE', 'frequency': 'single', 'patient_type': 'adult'},
                {'value': 4000, 'unit': 'mg', 'type': 'HAS_MAX_DAILY_DOSE', 'frequency': 'daily', 'patient_type': 'adult'},
                {'value': 3000, 'unit': 'mg', 'type': 'HAS_MAX_DAILY_DOSE', 'frequency': 'daily', 'patient_type': 'elderly'},
                # Pediatric
                {'value': 160, 'unit': 'mg', 'type': 'HAS_PEDIATRIC_DOSE', 'frequency': 'single', 'patient_type': 'child'},
                {'value': 15, 'unit': 'mg/kg', 'type': 'HAS_PEDIATRIC_DOSE', 'frequency': 'single', 'patient_type': 'child'},
                {'value': 75, 'unit': 'mg/kg', 'type': 'HAS_MAX_PEDIATRIC_DOSE', 'frequency': 'daily', 'patient_type': 'child'},
                # Liquid forms
                {'value': 80, 'unit': 'mg/mL', 'type': 'HAS_LIQUID_CONCENTRATION', 'frequency': 'single', 'patient_type': 'infant'},
            ],
            'indications': [
                {'condition': 'pain', 'severity': 'mild', 'description': 'relief of mild pain'},
                {'condition': 'mild pain', 'severity': 'mild', 'description': 'indicated for mild pain'},
                {'condition': 'fever', 'severity': 'mild', 'description': 'reduction of fever'},
                {'condition': 'headache', 'severity': 'mild', 'description': 'headache relief'},
                {'condition': 'toothache', 'severity': 'mild', 'description': 'toothache relief'},
                {'condition': 'cold', 'severity': 'mild', 'description': 'cold symptom relief'},
                {'condition': 'flu', 'severity': 'mild', 'description': 'flu symptom relief'},
            ],
            'warnings': [
                {'type': 'liver_warning', 'severity': 'severe', 'description': 'can cause liver damage'},
                {'type': 'overdose_warning', 'severity': 'severe', 'description': 'overdose causes liver failure'},
                {'type': 'alcohol_warning', 'severity': 'severe', 'description': 'with alcohol causes liver damage'},
                {'type': 'pregnancy_warning', 'severity': 'moderate', 'description': 'use in pregnancy requires caution'},
            ],
            'contraindications': [
                {'condition': 'liver disease', 'severity': 'high', 'description': 'contraindicated with severe liver disease'},
            ]
        },

        # ===================================================================
        # ASPIRIN - Complete data
        # ===================================================================
        {
            'drug': 'ASPIRIN',
            'generic': 'aspirin',
            'dosages': [
                {'value': 81, 'unit': 'mg', 'type': 'HAS_LOW_DOSE', 'frequency': 'daily', 'patient_type': 'adult'},
                {'value': 162, 'unit': 'mg', 'type': 'HAS_LOW_DOSE', 'frequency': 'daily', 'patient_type': 'adult'},
                {'value': 325, 'unit': 'mg', 'type': 'HAS_STANDARD_DOSE', 'frequency': 'single', 'patient_type': 'adult'},
                {'value': 500, 'unit': 'mg', 'type': 'HAS_STANDARD_DOSE', 'frequency': 'single', 'patient_type': 'adult'},
                {'value': 650, 'unit': 'mg', 'type': 'HAS_MAX_SINGLE_DOSE', 'frequency': 'single', 'patient_type': 'adult'},
                {'value': 975, 'unit': 'mg', 'type': 'HAS_MAX_DAILY_DOSE', 'frequency': 'daily', 'patient_type': 'adult'},
            ],
            'indications': [
                {'condition': 'pain', 'severity': 'mild', 'description': 'relief of mild pain'},
                {'condition': 'inflammation', 'severity': 'mild', 'description': 'anti-inflammatory'},
                {'condition': 'fever', 'severity': 'mild', 'description': 'fever reduction'},
                {'condition': 'headache', 'severity': 'mild', 'description': 'headache relief'},
                {'condition': 'arthritis', 'severity': 'moderate', 'description': 'arthritis treatment'},
                {'condition': 'cardiovascular', 'severity': 'moderate', 'description': 'cardiovascular protection'},
                {'condition': 'stroke prevention', 'severity': 'moderate', 'description': 'stroke prevention'},
                {'condition': 'heart attack', 'severity': 'high', 'description': 'heart attack prevention'},
            ],
            'warnings': [
                {'type': 'bleeding_warning', 'severity': 'moderate', 'description': 'may cause stomach bleeding'},
                {'type': 'gi_warning', 'severity': 'moderate', 'description': 'can cause gastrointestinal bleeding'},
                {'type': 'reye_syndrome_warning', 'severity': 'high', 'description': 'may cause Reye syndrome in children'},
                {'type': 'allergy_warning', 'severity': 'moderate', 'description': 'may cause allergic reactions'},
            ],
            'contraindications': [
                {'condition': 'children viral illness', 'severity': 'high', 'description': 'contraindicated in children with viral illness'},
                {'condition': 'bleeding disorders', 'severity': 'high', 'description': 'contraindicated with bleeding disorders'},
                {'condition': 'hemophilia', 'severity': 'high', 'description': 'contraindicated in hemophilia'},
                {'condition': 'surgery', 'severity': 'moderate', 'description': 'should be stopped before surgery'},
            ]
        },

        # ===================================================================
        # MORPHINE - Complete data
        # ===================================================================
        {
            'drug': 'MORPHINE',
            'generic': 'morphine',
            'dosages': [
                {'value': 5, 'unit': 'mg', 'type': 'HAS_STARTING_DOSE', 'frequency': 'single', 'patient_type': 'adult'},
                {'value': 10, 'unit': 'mg', 'type': 'HAS_STANDARD_DOSE', 'frequency': 'single', 'patient_type': 'adult'},
                {'value': 15, 'unit': 'mg', 'type': 'HAS_STANDARD_DOSE', 'frequency': 'single', 'patient_type': 'adult'},
                {'value': 30, 'unit': 'mg', 'type': 'HAS_MAX_SINGLE_DOSE', 'frequency': 'single', 'patient_type': 'adult'},
                {'value': 100, 'unit': 'mg', 'type': 'HAS_MAX_DAILY_DOSE', 'frequency': 'daily', 'patient_type': 'adult'},
                # IV dosing
                {'value': 2, 'unit': 'mg', 'type': 'HAS_IV_DOSE', 'frequency': 'single', 'patient_type': 'adult', 'route': 'IV'},
                {'value': 1, 'unit': 'mg', 'type': 'HAS_PCA_DOSE', 'frequency': 'single', 'patient_type': 'adult', 'route': 'PCA'},
                # Pediatric
                {'value': 0.1, 'unit': 'mg/kg', 'type': 'HAS_PEDIATRIC_DOSE', 'frequency': 'single', 'patient_type': 'child'},
            ],
            'indications': [
                {'condition': 'pain', 'severity': 'severe', 'description': 'management of severe pain'},
                {'condition': 'severe pain', 'severity': 'severe', 'description': 'indicated for severe pain management'},
                {'condition': 'post-operative pain', 'severity': 'severe', 'description': 'post-surgery pain'},
                {'condition': 'chronic pain', 'severity': 'severe', 'description': 'chronic pain management'},
                {'condition': 'cancer pain', 'severity': 'severe', 'description': 'cancer pain treatment'},
                {'condition': 'trauma pain', 'severity': 'severe', 'description': 'traumatic injury pain'},
                {'condition': 'end-of-life', 'severity': 'severe', 'description': 'palliative care'},
            ],
            'warnings': [
                {'type': 'respiratory_warning', 'severity': 'severe', 'description': 'can cause respiratory depression'},
                {'type': 'addiction_warning', 'severity': 'high', 'description': 'is addictive'},
                {'type': 'constipation_warning', 'severity': 'moderate', 'description': 'causes constipation'},
                {'type': 'sedation_warning', 'severity': 'moderate', 'description': 'causes drowsiness'},
                {'type': 'dependence_warning', 'severity': 'high', 'description': 'can cause physical dependence'},
            ],
            'contraindications': [
                {'condition': 'respiratory disease', 'severity': 'high', 'description': 'contraindicated with severe respiratory disease'},
                {'condition': 'head injury', 'severity': 'high', 'description': 'contraindicated with head injury'},
                {'condition': 'paralytic ileus', 'severity': 'high', 'description': 'contraindicated with paralytic ileus'},
            ]
        },

        # ===================================================================
        # METFORMIN - Complete data
        # ===================================================================
        {
            'drug': 'METFORMIN',
            'generic': 'metformin',
            'dosages': [
                {'value': 250, 'unit': 'mg', 'type': 'HAS_STARTING_DOSE', 'frequency': 'single', 'patient_type': 'adult'},
                {'value': 500, 'unit': 'mg', 'type': 'HAS_STANDARD_DOSE', 'frequency': 'single', 'patient_type': 'adult'},
                {'value': 850, 'unit': 'mg', 'type': 'HAS_STANDARD_DOSE', 'frequency': 'single', 'patient_type': 'adult'},
                {'value': 1000, 'unit': 'mg', 'type': 'HAS_STANDARD_DOSE', 'frequency': 'single', 'patient_type': 'adult'},
                {'value': 2000, 'unit': 'mg', 'type': 'HAS_MAX_DAILY_DOSE', 'frequency': 'daily', 'patient_type': 'adult'},
                {'value': 1500, 'unit': 'mg', 'type': 'HAS_XR_DOSE', 'frequency': 'daily', 'patient_type': 'adult', 'formulation': 'extended-release'},
            ],
            'indications': [
                {'condition': 'diabetes', 'severity': 'moderate', 'description': 'treatment of type 2 diabetes'},
                {'condition': 'type 2 diabetes', 'severity': 'moderate', 'description': 'type 2 diabetes treatment'},
                {'condition': 'blood sugar', 'severity': 'moderate', 'description': 'controls blood sugar'},
                {'condition': 'insulin resistance', 'severity': 'moderate', 'description': 'treats insulin resistance'},
            ],
            'warnings': [
                {'type': 'lactic_acidosis_warning', 'severity': 'severe', 'description': 'may cause lactic acidosis'},
                {'type': 'vitamin_b12_warning', 'severity': 'moderate', 'description': 'may reduce vitamin B12'},
            ],
            'contraindications': [
                {'condition': 'kidney disease', 'severity': 'high', 'description': 'contraindicated with severe kidney disease'},
                {'condition': 'liver disease', 'severity': 'high', 'description': 'contraindicated with liver disease'},
                {'condition': 'radiologic contrast', 'severity': 'high', 'description': 'contraindicated with IV contrast'},
            ]
        },
    ]

    try:
        # Clear existing data
        logger.info("Clearing existing data...")
        clear_query = "MATCH (n) DETACH DELETE n"
        client.execute_write(clear_query)
        logger.success("✓ Existing data cleared")

        # Insert comprehensive data
        for drug_data in comprehensive_data:
            drug_name = drug_data['drug']
            logger.info(f"\nInserting {drug_name}...")

            # Create drug node
            drug_query = """
            MERGE (d:Drug {name: $name, generic_name: $generic})
            RETURN d
            """
            client.execute_write(drug_query, {
                'name': drug_data['drug'],
                'generic': drug_data['generic']
            })
            logger.info(f"  ✓ Drug node created: {drug_name}")

            # Insert dosages
            for dosage in drug_data['dosages']:
                dosage_query = f"""
                MATCH (d:Drug {{generic_name: $drug}})
                MERGE (dose:Dosage {{
                    value: $value,
                    unit: $unit,
                    frequency: $frequency,
                    patient_type: $patient_type
                }})
                MERGE (d)-[:{dosage['type']}]->(dose)
                RETURN dose
                """
                client.execute_write(dosage_query, {
                    'drug': drug_data['generic'],
                    'value': dosage['value'],
                    'unit': dosage['unit'],
                    'frequency': dosage.get('frequency', 'single'),
                    'patient_type': dosage.get('patient_type', 'adult')
                })
            logger.info(f"  ✓ {len(drug_data['dosages'])} dosages inserted")

            # Insert indications
            for indication in drug_data['indications']:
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
                client.execute_write(indication_query, {
                    'drug': drug_data['generic'],
                    'condition': indication['condition'],
                    'severity': indication['severity'],
                    'description': indication['description']
                })
            logger.info(f"  ✓ {len(drug_data['indications'])} indications inserted")

            # Insert warnings
            for warning in drug_data['warnings']:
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
                client.execute_write(warning_query, {
                    'drug': drug_data['generic'],
                    'type': warning['type'],
                    'severity': warning['severity'],
                    'description': warning['description']
                })
            logger.info(f"  ✓ {len(drug_data['warnings'])} warnings inserted")

            # Insert contraindications
            if 'contraindications' in drug_data:
                for contra in drug_data['contraindications']:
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
                    client.execute_write(contra_query, {
                        'drug': drug_data['generic'],
                        'condition': contra['condition'],
                        'severity': contra['severity'],
                        'description': contra['description']
                    })
                logger.info(f"  ✓ {len(drug_data['contraindications'])} contraindications inserted")

        logger.success("\n" + "=" * 80)
        logger.success("✓ Comprehensive pharmaceutical data seeded successfully!")
        logger.success("=" * 80)

        # Print summary
        summary_query = """
        MATCH (d:Drug)
        OPTIONAL MATCH (d)-[:HAS_MAX_DAILY_DOSE|HAS_STANDARD_DOSE|HAS_MAX_SINGLE_DOSE]->(dose:Dosage)
        OPTIONAL MATCH (d)-[:TREATS]->(i:Indication)
        OPTIONAL MATCH (d)-[:HAS_WARNING]->(w:Warning)
        RETURN d.name as drug,
               count(DISTINCT dose) as dosages,
               count(DISTINCT i) as indications,
               count(DISTINCT w) as warnings
        ORDER BY drug
        """
        results = client.execute_read(summary_query)

        logger.info("\nDatabase Summary:")
        logger.info("-" * 80)
        for record in results:
            logger.info(f"  {record['drug']:15} | Dosages: {record['dosages']:2} | Indications: {record['indications']:2} | Warnings: {record['warnings']:2}")
        logger.info("-" * 80)

        client.close()
        return True

    except Exception as e:
        logger.error(f"Error seeding data: {e}")
        import traceback
        traceback.print_exc()
        client.close()
        return False


if __name__ == "__main__":
    success = seed_comprehensive_data()
    sys.exit(0 if success else 1)
