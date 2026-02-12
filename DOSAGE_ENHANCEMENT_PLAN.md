# Dosage Calculation Enhancement Plan
**Goal**: Fix "Maximum daily dose of ibuprofen is 3200mg" accuracy from 40% to 90%+

Date: 2026-01-22
Status: Planning Phase

---

## Problem Analysis

### Current Issue
```
Claim: "The maximum daily dose of ibuprofen is 3200mg for adults"
Current Result: 40% confidence, EG=0.5, RP=0.0

FDA Label Says: "do not exceed 6 tablets in 24 hours"
What's Missing:
  - Tablet strength information (800mg per tablet)
  - Calculation: 4 tablets × 800mg = 3200mg (prescription max)
  - Semantic equivalence: "do not exceed X tablets" = "maximum dose is X×strength mg"
```

### Root Causes
1. **Missing Structured Data**: Tablet strengths not extracted
2. **No Calculations**: System doesn't compute tablet count × strength
3. **Semantic Gap**: "do not exceed" ≠ "maximum dose" in current KG
4. **Incomplete Extraction**: Dosage patterns miss key information
5. **No Dose Equivalence**: Can't match 3200mg = 4×800mg

---

## Data Requirements

### 1. Tablet Strength Database
**What**: Drug name → Available strengths mapping
**Source**: RxNorm API + FDA NDC database
**Size**: ~500 common drugs × 2-5 strengths = **1,000-2,500 mappings**

Example:
```json
{
  "ibuprofen": {
    "strengths": ["200mg", "400mg", "600mg", "800mg"],
    "otc_strengths": ["200mg"],
    "prescription_strengths": ["400mg", "600mg", "800mg"],
    "common_forms": ["tablet", "capsule", "liquid"]
  }
}
```

**Estimated Records**: 1,000-2,500

---

### 2. Maximum Dosage Guidelines
**What**: Authoritative maximum daily doses
**Source**: FDA Professional Labeling, DailyMed, UpToDate
**Size**: ~500 drugs × 3 contexts (adult/pediatric/elderly) = **1,500 records**

Example:
```json
{
  "ibuprofen": {
    "adult_max_daily": {
      "otc": "1200mg",
      "prescription": "3200mg",
      "absolute_max": "3200mg"
    },
    "pediatric_max_daily": "40mg/kg",
    "single_dose_max": "800mg",
    "frequency_max": "every 4-6 hours"
  }
}
```

**Estimated Records**: 1,500

---

### 3. Enhanced FDA Label Facts
**What**: Re-extract with better patterns to capture calculations
**Current**: 6,339 facts (basic extraction)
**Target**: 15,000-20,000 facts (enhanced with calculations)

**New Fact Types**:
- Tablet strength specifications: "each tablet contains 800mg"
- Tablet count limits: "do not exceed 4 tablets"
- Time period specifications: "in 24 hours", "per day"
- Frequency limits: "every 4-6 hours"
- Maximum calculations: "total daily dose should not exceed 3200mg"

**Estimated New Facts**: 8,000-13,000 additional

---

### 4. DailyMed Structured Dosage Data
**What**: Secondary source with more explicit dosage info
**Source**: DailyMed API (https://dailymed.nlm.nih.gov/)
**Size**: ~500 common drugs

**Why Better Than OpenFDA**:
- More structured dosage sections
- Explicit maximum daily doses
- Better tablet strength specifications
- Clearer adult vs pediatric distinctions

**Estimated Facts**: 5,000-10,000

---

### 5. Dosage Calculation Rules
**What**: Logic for computing equivalent doses
**Type**: Rule-based system + validation data
**Size**: ~50-100 calculation patterns

Example Rules:
```python
# Rule 1: Tablet count × strength
"do not exceed 6 tablets" + "200mg per tablet" → "1200mg maximum"

# Rule 2: Frequency × single dose
"800mg every 6 hours" + "4 times per day" → "3200mg maximum"

# Rule 3: Explicit maximum
"total daily dosage should not exceed 3200mg" → "3200mg maximum"

# Rule 4: OTC vs Prescription
"OTC max 1200mg" + "prescription context" → "3200mg maximum"
```

**Estimated Rules**: 50-100 patterns

---

## Total Data Requirements Summary

| Data Type | Current | Needed | Source | Effort |
|-----------|---------|--------|--------|--------|
| Tablet Strengths | 0 | 1,000-2,500 | RxNorm API | 4 hours |
| Max Dosage Guidelines | 0 | 1,500 | FDA/DailyMed | 6 hours |
| Enhanced FDA Facts | 6,339 | 15,000-20,000 | OpenFDA (re-extract) | 8 hours |
| DailyMed Facts | 0 | 5,000-10,000 | DailyMed API | 12 hours |
| Calculation Rules | 0 | 50-100 | Manual + validation | 4 hours |
| **TOTAL** | **6,339** | **~30,000** | Multiple | **34 hours** |

---

## Context7 Documentation Needed

### 1. spaCy (for NLP and Entity Extraction)
**Needed Docs**:
- `spacy.io/api/entityruler` - Advanced pattern matching
- `spacy.io/api/dependencyparser` - Extract relationships between entities
- `spacy.io/usage/linguistic-features` - Custom entity patterns
- `spacy.io/api/matcher` - Complex pattern matching
- `spacy.io/usage/rule-based-matching` - Rule-based extraction

**Why**: Need to extract complex dosage patterns like:
- "each tablet contains X mg"
- "do not exceed Y tablets in Z hours"
- "maximum dose is X mg per day"

**Usage**:
```python
from spacy.matcher import Matcher
from spacy.tokens import Span

# Pattern: "do not exceed 6 tablets in 24 hours"
pattern = [
    {"LOWER": {"IN": ["do", "should"]}},
    {"LOWER": "not"},
    {"LOWER": "exceed"},
    {"IS_DIGIT": True, "OP": "?"},  # Optional number
    {"LOWER": {"IN": ["tablet", "tablets", "dose", "doses"]}},
    {"LOWER": "in", "OP": "?"},
    {"IS_DIGIT": True, "OP": "?"},
    {"LOWER": {"IN": ["hour", "hours", "day", "days"]}}
]
```

---

### 2. NetworkX (for Knowledge Graph Enhancement)
**Needed Docs**:
- `networkx.org/documentation/stable/reference/algorithms/isomorphism.html` - Graph matching
- `networkx.org/documentation/stable/reference/algorithms/shortest_paths.html` - Path finding
- `networkx.org/documentation/stable/reference/classes/digraph.html` - Directed graphs
- `networkx.org/documentation/stable/reference/algorithms/dag.html` - Graph algorithms

**Why**: Need to enhance KG with:
- Dosage calculation nodes
- Strength and quantity relations
- Semantic equivalence paths

**Usage**:
```python
# Enhanced KG structure
claim_kg.add_node("ibuprofen", type="drug")
claim_kg.add_node("3200mg", type="dose_amount")
claim_kg.add_node("daily", type="time_period")
claim_kg.add_node("maximum", type="dose_limit")

claim_kg.add_edge("ibuprofen", "3200mg", relation_type="has_max_dose")
claim_kg.add_edge("3200mg", "daily", relation_type="per_time_period")

# Evidence KG (from FDA)
evidence_kg.add_node("ibuprofen", type="drug")
evidence_kg.add_node("4 tablets", type="tablet_count")
evidence_kg.add_node("800mg", type="tablet_strength")
evidence_kg.add_node("24 hours", type="time_period")

# Need to match: 4 tablets × 800mg = 3200mg
```

---

### 3. Pydantic (for Data Validation)
**Needed Docs**:
- `docs.pydantic.dev/latest/concepts/validators` - Custom validators
- `docs.pydantic.dev/latest/concepts/fields` - Field validation
- `docs.pydantic.dev/latest/concepts/models` - Model structure
- `docs.pydantic.dev/latest/concepts/types` - Custom types

**Why**: Need to validate:
- Dosage units (mg, g, mcg)
- Numeric ranges (0-10000mg)
- Time periods (hours, days)
- Calculation correctness

**Usage**:
```python
from pydantic import BaseModel, Field, field_validator

class DosageCalculation(BaseModel):
    drug_name: str
    tablet_strength: float = Field(gt=0, description="mg per tablet")
    tablet_count: int = Field(gt=0, le=100)
    time_period_hours: int = Field(gt=0, le=24)
    calculated_daily_max: float

    @field_validator('calculated_daily_max')
    @classmethod
    def validate_calculation(cls, v, info):
        strength = info.data.get('tablet_strength')
        count = info.data.get('tablet_count')
        expected = strength * count
        if abs(v - expected) > 0.01:
            raise ValueError(f'Calculation error: {v} != {expected}')
        return v
```

---

### 4. Sentence-Transformers (for Semantic Similarity)
**Needed Docs**:
- `sbert.net/docs/usage/semantic_textual_similarity.html` - Semantic matching
- `sbert.net/docs/training/overview.html` - Fine-tuning (optional)
- `sbert.net/examples/applications/computing-embeddings/README.html` - Embeddings

**Why**: Need to understand semantic equivalence:
- "maximum dose" ≈ "do not exceed"
- "3200mg daily" ≈ "4 tablets of 800mg per day"
- "total daily dosage" ≈ "maximum daily dose"

**Usage**:
```python
from sentence_transformers import SentenceTransformer, util

model = SentenceTransformer('all-MiniLM-L6-v2')

# Semantic similarity between equivalent statements
claim = "maximum daily dose of ibuprofen is 3200mg"
evidence = "do not exceed 4 tablets of 800mg ibuprofen in 24 hours"

claim_emb = model.encode(claim)
evidence_emb = model.encode(evidence)

similarity = util.cos_sim(claim_emb, evidence_emb)
# Should be high despite different wording
```

---

### 5. Regex / re (for Pattern Matching)
**Needed Docs**:
- `docs.python.org/3/library/re.html` - Regular expressions
- `docs.python.org/3/howto/regex.html` - Regex HOWTO

**Why**: Extract structured dosage information:
- Numbers: "3200", "800", "4"
- Units: "mg", "g", "mcg", "ml"
- Time periods: "24 hours", "per day", "daily"
- Tablet counts: "6 tablets", "4 doses"

**Usage**:
```python
import re

# Pattern: "X mg" or "X mg/Y hours"
DOSAGE_PATTERN = r'(\d+(?:\.\d+)?)\s*(mg|g|mcg|ml)'

# Pattern: "X tablets"
TABLET_COUNT_PATTERN = r'(\d+)\s*(?:tablet|tablets|dose|doses|capsule|capsules)'

# Pattern: "in X hours" or "per day"
TIME_PERIOD_PATTERN = r'(?:in|per|every)\s+(\d+)?\s*(hour|hours|day|days)'

# Pattern: "do not exceed" or "maximum"
LIMIT_PATTERN = r'(?:do not exceed|maximum|max|should not exceed|limit)'
```

---

### 6. Pandas (for Data Processing)
**Needed Docs**:
- `pandas.pydata.org/docs/user_guide/merging.html` - Joining datasets
- `pandas.pydata.org/docs/user_guide/groupby.html` - Aggregations
- `pandas.pydata.org/docs/user_guide/missing_data.html` - Handling gaps

**Why**: Process and merge multiple data sources:
- RxNorm strengths + OpenFDA labels
- DailyMed data + calculated maximums
- Validation and deduplication

---

### 7. NumPy (for Numerical Calculations)
**Needed Docs**:
- `numpy.org/doc/stable/reference/routines.math.html` - Math operations
- `numpy.org/doc/stable/reference/routines.logic.html` - Logical operations

**Why**: Dosage calculations and validations:
- Unit conversions (g → mg, mcg → mg)
- Range checking (0-10000mg)
- Tolerance comparison (3200 ≈ 3200.0)

---

## Context7 Queries to Make

### Before Starting:
1. `resolve-library-id` for "spacy" + "entity extraction patterns"
2. `resolve-library-id` for "networkx" + "graph algorithms"
3. `resolve-library-id` for "pydantic" + "data validation"
4. `resolve-library-id` for "sentence-transformers" + "semantic similarity"

### During Implementation:
1. `query-docs` for spaCy EntityRuler patterns for medical text
2. `query-docs` for NetworkX graph isomorphism and matching
3. `query-docs` for Pydantic custom validators for dosages
4. `query-docs` for SentenceTransformers fine-tuning on domain text

---

## Architecture Overview

```
┌─────────────────────────────────────────────────────────────┐
│                     Data Sources                             │
├─────────────────────────────────────────────────────────────┤
│ 1. OpenFDA (Enhanced Extraction)    → 15,000 facts          │
│ 2. DailyMed API                     → 5,000 facts           │
│ 3. RxNorm API                       → 2,500 strengths       │
│ 4. Manual Guidelines                → 1,500 max doses       │
└────────────────┬────────────────────────────────────────────┘
                 │
                 ▼
┌─────────────────────────────────────────────────────────────┐
│              Extraction & Calculation Layer                  │
├─────────────────────────────────────────────────────────────┤
│ • Enhanced spaCy patterns                                    │
│ • Dosage calculation engine                                  │
│ • Unit normalization (mg, g, mcg)                           │
│ • Tablet strength resolver                                   │
│ • Semantic equivalence matcher                               │
└────────────────┬────────────────────────────────────────────┘
                 │
                 ▼
┌─────────────────────────────────────────────────────────────┐
│                   PostgreSQL Database                        │
├─────────────────────────────────────────────────────────────┤
│ facts table (enhanced):                                      │
│   - statement (text)                                         │
│   - drug_name (text)                                         │
│   - tablet_strength (numeric)  ← NEW                        │
│   - tablet_count (numeric)     ← NEW                        │
│   - max_daily_mg (numeric)     ← NEW                        │
│   - dose_context (enum)        ← NEW (otc/rx/pediatric)    │
│   - calculation_source (text)  ← NEW                        │
│   - embedding (vector)                                       │
└────────────────┬────────────────────────────────────────────┘
                 │
                 ▼
┌─────────────────────────────────────────────────────────────┐
│              Enhanced HalluGraph Detector                    │
├─────────────────────────────────────────────────────────────┤
│ • Build KG with dosage calculation nodes                     │
│ • Match semantically equivalent statements                   │
│ • Calculate dose equivalence                                 │
│ • Return confidence with calculation proof                   │
└─────────────────────────────────────────────────────────────┘
```

---

## Success Criteria

### Minimum Viable (Phase 1)
- ✅ Extract tablet strengths from FDA labels
- ✅ Extract tablet count limits from FDA labels
- ✅ Calculate maximum daily doses (count × strength)
- ✅ "Maximum daily dose of ibuprofen is 3200mg" → **80%+ confidence**

### Good (Phase 2)
- ✅ Integrate DailyMed data
- ✅ Add RxNorm strength database
- ✅ Handle OTC vs prescription context
- ✅ "Maximum daily dose of ibuprofen is 3200mg" → **90%+ confidence**

### Excellent (Phase 3)
- ✅ Semantic equivalence matching
- ✅ Unit conversion (g, mg, mcg)
- ✅ Age-specific dosages (adult, pediatric, elderly)
- ✅ Frequency calculations (every 4-6 hours = 4-6x daily)
- ✅ "Maximum daily dose of ibuprofen is 3200mg" → **95%+ confidence**

---

## Testing Plan

### Test Cases

#### 1. Ibuprofen (Original Failing Case)
```json
{
  "claim": "The maximum daily dose of ibuprofen is 3200mg for adults",
  "expected_confidence": ">= 90%",
  "expected_verdict": "certified",
  "evidence_should_include": [
    "4 tablets of 800mg per day",
    "do not exceed 3200mg in 24 hours",
    "maximum dose: 3200mg daily"
  ]
}
```

#### 2. Acetaminophen (Common Drug)
```json
{
  "claim": "The maximum daily dose of acetaminophen is 4000mg",
  "expected_confidence": ">= 90%",
  "expected_verdict": "certified"
}
```

#### 3. Different Units
```json
{
  "claim": "The maximum daily dose of acetaminophen is 4g",
  "expected_confidence": ">= 90%",
  "expected_verdict": "certified",
  "notes": "4g = 4000mg, should match"
}
```

#### 4. False Maximum (Should Reject)
```json
{
  "claim": "The maximum daily dose of ibuprofen is 10000mg",
  "expected_confidence": "< 30%",
  "expected_verdict": "pending_review",
  "expected_risk": "high"
}
```

#### 5. OTC vs Prescription Context
```json
{
  "claim": "The maximum OTC dose of ibuprofen is 1200mg per day",
  "expected_confidence": ">= 90%",
  "expected_verdict": "certified"
}
```

#### 6. Frequency-Based Calculation
```json
{
  "claim": "Ibuprofen 800mg can be taken every 6 hours",
  "expected_confidence": ">= 90%",
  "expected_verdict": "certified",
  "calculation": "800mg × 4 times = 3200mg max"
}
```

### Test Dataset
- **10 common drugs** with known maximum doses
- **5 true claims** (should certify with 90%+)
- **5 false claims** (should reject with <30%)
- **5 edge cases** (unit conversion, context-specific)

**Total Test Cases**: 20

---

## Estimated Timeline

### Phase 1: Data Collection (1 week)
- Day 1-2: RxNorm tablet strength integration (8 hours)
- Day 3-4: Enhanced OpenFDA extraction (16 hours)
- Day 5: Manual maximum dosage guidelines (8 hours)

### Phase 2: Calculation Engine (1 week)
- Day 1-2: Dosage calculation logic (16 hours)
- Day 3-4: Enhanced entity extraction (16 hours)
- Day 5: Unit normalization and validation (8 hours)

### Phase 3: Integration & Testing (3 days)
- Day 1: Database schema updates (8 hours)
- Day 2: HalluGraph detector enhancement (8 hours)
- Day 3: Comprehensive testing (8 hours)

**Total Estimated Time**: 88 hours (~2.5 weeks)

---

## Risk Assessment

### High Risk
- **RxNorm API availability**: May have rate limits
  - Mitigation: Cache responses, batch requests

- **Data quality**: OpenFDA may have incomplete dosage info
  - Mitigation: Use multiple sources (DailyMed, manual guidelines)

### Medium Risk
- **Calculation complexity**: Many edge cases (pediatric, elderly, renal impairment)
  - Mitigation: Start with adult doses only, expand later

- **Semantic matching**: "maximum" vs "do not exceed" requires tuning
  - Mitigation: Use sentence-transformers, validate with test cases

### Low Risk
- **Database schema changes**: Non-breaking additions
  - Mitigation: Use migrations, maintain backward compatibility

---

## Next Steps

1. **Review and Approve This Plan**
2. **Consult Context7 Docs** (see list above)
3. **Create Todo List** (detailed implementation tasks)
4. **Start Phase 1: Data Collection**

