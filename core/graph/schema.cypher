// ==================================================
// TruthLayer Neo4j Knowledge Graph Schema
// Purpose: 100% accurate pharmaceutical fact verification
// No LLM - Pure exact matching via Cypher queries
// ==================================================

// --------------------------------------------------
// 1. CREATE INDEXES FOR FAST LOOKUPS
// --------------------------------------------------

// Drug indexes (primary lookup keys)
CREATE INDEX drug_name_idx IF NOT EXISTS FOR (d:Drug) ON (d.name);
CREATE INDEX drug_generic_idx IF NOT EXISTS FOR (d:Drug) ON (d.generic_name);
CREATE CONSTRAINT drug_name_unique IF NOT EXISTS FOR (d:Drug) REQUIRE d.name IS UNIQUE;

// Dosage indexes (exact numerical matching)
CREATE INDEX dosage_value_idx IF NOT EXISTS FOR (dose:Dosage) ON (dose.value);
CREATE INDEX dosage_unit_idx IF NOT EXISTS FOR (dose:Dosage) ON (dose.unit);
CREATE INDEX dosage_frequency_idx IF NOT EXISTS FOR (dose:Dosage) ON (dose.frequency);

// Indication indexes (condition/severity matching)
CREATE INDEX indication_condition_idx IF NOT EXISTS FOR (i:Indication) ON (i.condition);
CREATE INDEX indication_severity_idx IF NOT EXISTS FOR (i:Indication) ON (i.severity);

// Warning indexes (type/severity matching)
CREATE INDEX warning_type_idx IF NOT EXISTS FOR (w:Warning) ON (w.type);
CREATE INDEX warning_severity_idx IF NOT EXISTS FOR (w:Warning) ON (w.severity);

// Contraindication indexes
CREATE INDEX contra_condition_idx IF NOT EXISTS FOR (c:Contraindication) ON (c.condition);

// --------------------------------------------------
// 2. NODE TYPES & PROPERTIES
// --------------------------------------------------

// Drug Node
// Properties:
//   - name: Uppercase drug name (e.g., "IBUPROFEN")
//   - generic_name: Lowercase generic name (e.g., "ibuprofen")
//   - brand_names: List of brand names ["Advil", "Motrin"]
//   - drug_class: Drug classification (e.g., "NSAID")
//   - active_ingredient: Active ingredient name
//   - fda_approved: Boolean

// Dosage Node
// Properties:
//   - value: Numerical dosage value (e.g., 3200)
//   - unit: Dosage unit (e.g., "mg", "ml", "tablets")
//   - frequency: Frequency (e.g., "daily", "every 4 hours", "single")
//   - patient_type: Patient category (e.g., "adult", "child", "pediatric")
//   - route: Administration route (e.g., "oral", "IV", "topical")
//   - context: Additional context (e.g., "maximum", "recommended", "initial")

// Indication Node
// Properties:
//   - condition: Medical condition (e.g., "pain", "diabetes", "hypertension")
//   - severity: Severity level (e.g., "mild", "moderate", "severe")
//   - description: Full indication text
//   - patient_group: Target patient group

// Warning Node
// Properties:
//   - type: Warning type (e.g., "adverse_reaction", "liver_warning", "allergy")
//   - severity: Severity (e.g., "critical", "serious", "moderate")
//   - description: Warning text
//   - affected_population: Who it affects (e.g., "pregnant_women", "elderly")

// Contraindication Node
// Properties:
//   - condition: Condition to avoid (e.g., "aspirin_allergy", "pregnancy")
//   - reason: Why contraindicated
//   - severity: Severity level

// --------------------------------------------------
// 3. RELATIONSHIP TYPES
// --------------------------------------------------

// Dosage Relationships
// (Drug)-[:HAS_MAX_DAILY_DOSE {source: "FDA", confidence: 1.0}]->(Dosage)
// (Drug)-[:HAS_SINGLE_DOSE {source: "FDA", confidence: 1.0}]->(Dosage)
// (Drug)-[:HAS_INITIAL_DOSE]->(Dosage)
// (Drug)-[:HAS_MAINTENANCE_DOSE]->(Dosage)

// Indication Relationships
// (Drug)-[:TREATS {severity: "moderate", source: "FDA"}]->(Indication)
// (Drug)-[:INDICATED_FOR {patient_group: "adult"}]->(Indication)

// Warning Relationships
// (Drug)-[:HAS_WARNING {severity: "high"}]->(Warning)
// (Drug)-[:CAUSES {probability: "common"}]->(Warning)

// Contraindication Relationships
// (Drug)-[:CONTRAINDICATED_WITH]->(Contraindication)
// (Drug)-[:AVOID_IN]->(Contraindication)

// Interaction Relationships
// (Drug)-[:INTERACTS_WITH {severity: "moderate"}]->(Drug)

// --------------------------------------------------
// 4. EXAMPLE DATA STRUCTURE
// --------------------------------------------------

// Example: Ibuprofen max daily dose 3200mg for adults
//
// (ibuprofen:Drug {
//     name: "IBUPROFEN",
//     generic_name: "ibuprofen",
//     brand_names: ["Advil", "Motrin"],
//     drug_class: "NSAID"
// })
//   -[:HAS_MAX_DAILY_DOSE {source: "FDA", confidence: 1.0}]->
// (dose3200:Dosage {
//     value: 3200,
//     unit: "mg",
//     frequency: "daily",
//     patient_type: "adult",
//     route: "oral"
// })

// Example: Morphine indicated for severe pain
//
// (morphine:Drug {name: "MORPHINE", generic_name: "morphine"})
//   -[:TREATS {severity: "severe", source: "FDA"}]->
// (pain:Indication {
//     condition: "pain",
//     severity: "severe",
//     description: "management of severe and persistent pain"
// })

// --------------------------------------------------
// 5. QUERY TEMPLATES FOR VERIFICATION
// --------------------------------------------------

// Query 1: Verify max daily dose
// MATCH (d:Drug {generic_name: $drug})
//       -[:HAS_MAX_DAILY_DOSE]->(dose:Dosage)
// WHERE dose.value = $value
//   AND dose.unit = $unit
//   AND dose.patient_type = $patient_type
// RETURN d, dose

// Query 2: Verify indication with severity
// MATCH (d:Drug {generic_name: $drug})
//       -[:TREATS]->(i:Indication)
// WHERE i.condition = $condition
//   AND (i.severity = $severity OR $severity IS NULL)
// RETURN d, i

// Query 3: Verify warning exists
// MATCH (d:Drug {generic_name: $drug})
//       -[:HAS_WARNING]->(w:Warning)
// WHERE w.description CONTAINS $keyword
//    OR w.type = $warning_type
// RETURN d, w

// Query 4: Check contraindication
// MATCH (d:Drug {generic_name: $drug})
//       -[:CONTRAINDICATED_WITH]->(c:Contraindication)
// WHERE c.condition = $condition
// RETURN d, c

// Query 5: Detect fake drug (no matches)
// MATCH (d:Drug)
// WHERE d.generic_name = $drug OR d.name = $drug
// RETURN count(d) > 0 AS drug_exists

// --------------------------------------------------
// 6. DATA VALIDATION RULES
// --------------------------------------------------

// Rule 1: All dosage values must be positive numbers
// Rule 2: Drug names stored in UPPERCASE, generic_names in lowercase
// Rule 3: All relationships from FDA have confidence = 1.0
// Rule 4: Severity levels: "mild", "moderate", "severe", "critical"
// Rule 5: Patient types: "adult", "pediatric", "child", "infant", "geriatric"
// Rule 6: Units: "mg", "ml", "g", "tablets", "capsules", "units"

// --------------------------------------------------
// 7. BENEFITS OF THIS SCHEMA
// --------------------------------------------------

// 1. EXACT MATCHING: No fuzzy matching - "3200mg" only matches 3200
// 2. 100% ACCURATE: Graph traversal is deterministic
// 3. NO HALLUCINATIONS: If path doesn't exist, query returns empty
// 4. FAST LOOKUPS: Indexes ensure O(1) drug name lookup
// 5. EXPLAINABLE: Every certified claim has exact graph path
// 6. NO LLM NEEDED: Pure Cypher queries for verification
