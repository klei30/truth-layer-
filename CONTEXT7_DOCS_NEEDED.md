# Context7 Documentation Requirements
**For Dosage Calculation Enhancement**

Date: 2026-01-22
Purpose: List all Context7 documentation needed before implementing dosage enhancement

---

## Required Libraries and Documentation

### 1. spaCy - Natural Language Processing
**Priority**: HIGH (Core dependency)

**Needed Documentation**:
- Entity extraction with custom patterns
- Dependency parsing for relation extraction
- Token matching for complex patterns
- Rule-based matching systems
- Custom entity rulers

**Specific Topics**:
```
1. How to create custom EntityRuler patterns for medical dosages
   - Pattern: "do not exceed X tablets in Y hours"
   - Pattern: "each tablet contains X mg"
   - Pattern: "maximum daily dose is X mg"

2. How to extract relationships between entities using dependency parsing
   - Extract: drug → has_strength → "800mg"
   - Extract: drug → max_count → "6 tablets"
   - Extract: limit → time_period → "24 hours"

3. How to handle numeric entities with units
   - Extract: "3200mg" → quantity=3200, unit="mg"
   - Extract: "4 tablets" → quantity=4, unit="tablets"
   - Extract: "24 hours" → quantity=24, unit="hours"

4. How to match complex patterns with optional components
   - Pattern: "[do|should] not exceed X [tablets|doses] in Y [hours|days]"
   - Pattern: "maximum [daily|per day] dose [is|of] X mg"
```

---

### 2. NetworkX - Knowledge Graph Operations
**Priority**: HIGH (Core dependency)

**Needed Documentation**:
- Directed graph construction and manipulation
- Graph isomorphism and subgraph matching
- Path finding algorithms
- Node and edge attribute handling
- Graph comparison algorithms

**Specific Topics**:
```
1. How to create directed graphs with typed nodes and edges
   - Node types: drug, dosage, strength, limit, time_period
   - Edge types: has_strength, has_max, per_period, equivalent_to

2. How to compare two graphs for semantic equivalence
   - Compare: claim KG vs evidence KG
   - Handle: different phrasing, same meaning
   - Example: "maximum 3200mg" ≈ "do not exceed 4 tablets of 800mg"

3. How to find paths between nodes
   - Path: drug → strength → calculation → max_daily
   - Use for: tracing dosage calculations

4. How to add calculated nodes to existing graph
   - Add node: "3200mg" (calculated from 4×800)
   - Add edge: calculation_result → equivalence → "3200mg"
```

---

### 3. Pydantic - Data Validation
**Priority**: MEDIUM (Important for data quality)

**Needed Documentation**:
- Custom validators for complex rules
- Nested model validation
- Field constraints and validation
- Custom types and validators
- Validation errors and handling

**Specific Topics**:
```
1. How to create custom validators for dosage calculations
   - Validate: tablet_count × tablet_strength = calculated_max
   - Validate: unit conversion (4g = 4000mg)
   - Validate: range checking (0 < dose < 10000mg)

2. How to validate nested models
   - Model: DosageFact
     - drug_name: str
     - strength: DosageAmount (value + unit)
     - limit: DosageLimit (max_count + time_period)
     - calculated: DosageAmount (computed max)

3. How to create custom field types for units
   - Type: DosageUnit (mg, g, mcg, ml)
   - Type: TimeUnit (hours, days)
   - Type: ContextType (otc, prescription, pediatric)

4. How to handle validation errors gracefully
   - Catch validation errors during ingestion
   - Log invalid data without crashing
   - Return validation report
```

---

### 4. Sentence-Transformers - Semantic Similarity
**Priority**: MEDIUM (For semantic matching)

**Needed Documentation**:
- Computing semantic similarity between texts
- Understanding similarity scores
- Fine-tuning models on domain data (optional)
- Batch encoding for efficiency
- Similarity thresholds

**Specific Topics**:
```
1. How to compute semantic similarity between dosage statements
   - Compare: "maximum daily dose is 3200mg"
   - With: "do not exceed 4 tablets of 800mg per day"
   - Expected: High similarity despite different wording

2. How to interpret similarity scores
   - What score indicates semantic equivalence?
   - Threshold for dosage matching (suggested: 0.7-0.8)

3. How to encode batches of statements efficiently
   - Encode all evidence statements at once
   - Compare claim to batch of evidence

4. How to handle domain-specific terminology
   - Medical terms: "maximum", "do not exceed", "limit"
   - Dosage units: "mg", "g", "tablets", "doses"
   - Time periods: "daily", "per day", "in 24 hours"
```

---

### 5. Python re (Regular Expressions)
**Priority**: HIGH (For pattern extraction)

**Needed Documentation**:
- Advanced regex patterns
- Capturing groups
- Optional patterns
- Lookahead/lookbehind
- Unicode and digit matching

**Specific Topics**:
```
1. How to extract dosage amounts with units
   - Pattern: r'(\d+(?:\.\d+)?)\s*(mg|g|mcg|ml|tablets?|doses?)'
   - Extract: "3200mg" → (3200, "mg")
   - Extract: "6 tablets" → (6, "tablets")

2. How to extract time periods
   - Pattern: r'(?:in|per|every)\s+(\d+)?\s*(hours?|days?)'
   - Extract: "in 24 hours" → (24, "hours")
   - Extract: "per day" → (1, "day")

3. How to extract limit phrases
   - Pattern: r'(?:do not exceed|maximum|max|should not exceed)'
   - Context: Preceding dosage information

4. How to handle optional components
   - Pattern: r'(\d+)?\s*tablets?' → Matches "tablets" or "6 tablets"
   - Pattern: r'(?:daily|per day)?' → Optional time specification
```

---

### 6. Pandas - Data Processing
**Priority**: MEDIUM (For data merging)

**Needed Documentation**:
- Merging and joining datasets
- Handling missing data
- Grouping and aggregation
- Data deduplication
- Data validation

**Specific Topics**:
```
1. How to merge RxNorm strengths with OpenFDA facts
   - Left join on drug_name
   - Handle missing strengths
   - Deduplicate combined data

2. How to aggregate dosage data
   - Group by: drug_name
   - Aggregate: max_daily_dose, available_strengths
   - Handle conflicts (multiple sources, different values)

3. How to handle missing data
   - Fill missing strengths from alternative sources
   - Flag incomplete dosage information
   - Maintain data quality metrics

4. How to validate data consistency
   - Check: calculated_max = tablet_count × tablet_strength
   - Check: all required fields present
   - Check: no duplicate fact_ids
```

---

### 7. NumPy - Numerical Operations
**Priority**: LOW (Simple calculations)

**Needed Documentation**:
- Basic arithmetic operations
- Array operations
- Tolerance comparison (floating point)
- Unit conversion

**Specific Topics**:
```
1. How to perform unit conversions
   - Convert: g → mg (multiply by 1000)
   - Convert: mcg → mg (divide by 1000)
   - Convert: ml → mg (requires density, skip for MVP)

2. How to compare floating point numbers with tolerance
   - Check: 3200.0 == 3200.00001 (within tolerance)
   - Tolerance: 0.01mg for dosages

3. How to validate numeric ranges
   - Check: 0 < dosage < 10000 (reasonable maximum)
   - Check: 1 <= tablet_count <= 100
```

---

## Priority Order for Context7 Consultation

### Phase 1: Before Writing Any Code
1. ✅ **spaCy** - Entity extraction patterns (CRITICAL)
2. ✅ **Python re** - Regex patterns (CRITICAL)
3. ✅ **NetworkX** - Graph operations (CRITICAL)

### Phase 2: During Implementation
4. **Pydantic** - Data validation
5. **Sentence-Transformers** - Semantic matching
6. **Pandas** - Data merging

### Phase 3: Optimization (Optional)
7. **NumPy** - Numerical operations

---

## Example Queries for Context7

### Query 1: spaCy EntityRuler
```
Library: spacy
Query: "How to create custom entity extraction patterns for medical dosages
        including patterns like 'do not exceed X tablets' and 'maximum dose
        is X mg' with optional components and numeric extraction"
```

### Query 2: NetworkX Graph Matching
```
Library: networkx
Query: "How to compare two directed graphs for semantic equivalence where
        nodes represent medical concepts and edges represent relationships,
        including handling equivalent but differently phrased statements"
```

### Query 3: Pydantic Custom Validators
```
Library: pydantic
Query: "How to create custom validators for dosage calculations that validate
        mathematical relationships between fields like tablet_count ×
        tablet_strength = calculated_maximum with error handling"
```

### Query 4: Sentence-Transformers Similarity
```
Library: sentence-transformers
Query: "How to compute semantic similarity between medical dosage statements
        and interpret similarity scores to determine if two differently phrased
        statements mean the same thing"
```

---

## Documentation Checklist

Before starting implementation, ensure you have documentation for:

- [ ] spaCy custom entity patterns
- [ ] spaCy dependency parsing
- [ ] Python regex for dosage extraction
- [ ] NetworkX directed graph operations
- [ ] NetworkX graph comparison
- [ ] Pydantic custom validators
- [ ] Pydantic nested models
- [ ] Sentence-Transformers similarity computation
- [ ] Pandas data merging
- [ ] NumPy unit conversions

---

## Expected Outcome

After consulting all documentation, you should understand:

1. **How to extract** tablet strengths, counts, and limits from text
2. **How to build** enhanced knowledge graphs with dosage calculations
3. **How to validate** dosage data for correctness
4. **How to match** semantically equivalent dosage statements
5. **How to process** data from multiple sources efficiently

This will enable implementation of the dosage enhancement with confidence and without trial-and-error coding.

