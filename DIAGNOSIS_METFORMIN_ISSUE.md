# Root Cause Analysis: Metformin Low Confidence Issue

## Problem Summary
The claim "Metformin is used to treat type 2 diabetes" is medically accurate and FDA-approved, but TruthLayer:
- Returns **low confidence (46-50%)**
- Marks as **high risk**
- Routes to **expert review**

This is incorrect. Expected: **confidence ≥0.90, low risk, auto-certified**.

---

## Root Causes Identified

### 1. Drug Name Mismatch (PRIMARY CAUSE)
**Issue**: Case sensitivity and salt form mismatch

| Component | Value |
|-----------|-------|
| Claim text | "Metformin" (generic name, lowercase) |
| Database | "METFORMIN HYDROCHLORIDE" (salt form, uppercase) |
| Result | **Entity NOT matched** → EG = 0.0 |

**Evidence**:
```sql
SELECT drug_name, COUNT(*) FROM facts WHERE drug_name LIKE '%METFORMIN%';
-- Returns: METFORMIN HYDROCHLORIDE (160 facts)
-- Does NOT match: "metformin" or "Metformin"
```

**Impact**: Entity Grounding (EG) = 0.0 because exact string match fails.

---

### 2. Entity Grounding Returns 0.0
**Location**: `core/hallugraph/entity_extractor.py` → `calculate_entity_grounding()`

**Logic**:
```python
def calculate_entity_grounding(claim_entities, evidence_entities):
    grounded = claim_entities.intersection(evidence_entities)  # EXACT MATCH
    return len(grounded) / len(claim_entities)
```

**Problem**: Uses exact string matching (case-sensitive, requires full match)

**For Metformin**:
- Claim entities: `{"metformin"}` (extracted lowercase)
- Evidence entities: `{"METFORMIN HYDROCHLORIDE", "glycemic", "biguanide", ...}`
- Intersection: `{}` (empty)
- EG score: **0.0 / 1 = 0.0**

---

### 3. Low Confidence Calculation
**Location**: `core/confidence/scorer.py` → `calculate_combined_confidence()`

**Weights**:
```python
similarity_weight = 0.4
entity_grounding_weight = 0.3  # ← This is 0.0 for Metformin
relation_preservation_weight = 0.3
```

**For Metformin claim**:
```
Assume:
- Similarity: 0.85 (vector search works well)
- Entity Grounding: 0.0 (mismatch)
- Relation Preservation: 1.0 (relation "treats diabetes" is preserved)

Combined = 0.4 * 0.85 + 0.3 * 0.0 + 0.3 * 1.0
         = 0.34 + 0.0 + 0.30
         = 0.64  (64%)
```

**Result**: Confidence **~0.50-0.64**, below threshold of **0.70**.

---

### 4. High Risk Assessment
**Location**: `core/certification/engine.py` → `_assess_risk()`

```python
if confidence < 0.7:
    return "high"
```

**For Metformin**: confidence = 0.64 → risk = **"high"**

---

### 5. Expert Review Routing
**Location**: `core/certification/engine.py` → `_requires_expert_review()`

```python
if risk_level == "high":
    return True
if confidence < settings.confidence_threshold:  # 0.70
    return True
```

**For Metformin**: Both conditions TRUE → **routes to expert review**

---

## Evidence Duplication Issue

**Problem**: Same FDA label text repeated multiple times

**Example**:
```json
{
  "evidence": [
    {"statement": "Metformin hydrochloride extended-release tablets are a biguanide indicated...", "fact_id": "FDA-001"},
    {"statement": "Metformin hydrochloride extended-release tablets are a biguanide indicated...", "fact_id": "FDA-002"},
    {"statement": "Metformin hydrochloride extended-release tablets are a biguanide indicated...", "fact_id": "FDA-003"}
  ]
}
```

**Root Cause**: OpenFDA data has multiple entries for:
- Immediate-release formulation
- Extended-release formulation
- Different manufacturers
- Same indication text repeated

**Impact**: Inflates "5 sources" count but doesn't add new information.

---

## Fixes Required

### Priority 1: Drug Name Normalization (CRITICAL)

**File**: `core/hallugraph/entity_extractor.py`

**Add normalization function**:
```python
def normalize_drug_name(self, drug_name: str) -> str:
    """
    Normalize drug names for matching.

    Removes:
    - Salt forms (hydrochloride, calcium, sodium, etc.)
    - Case differences
    - Extra whitespace
    """
    drug = drug_name.lower().strip()

    # Remove common salt forms
    salt_forms = [
        "hydrochloride", "hcl", "calcium", "sodium", "potassium",
        "sulfate", "mesylate", "maleate", "succinate", "tartrate",
        "phosphate", "acetate", "citrate", "besylate", "fumarate"
    ]

    for salt in salt_forms:
        drug = re.sub(rf'\b{salt}\b', '', drug, flags=re.IGNORECASE)

    # Clean up extra spaces
    drug = re.sub(r'\s+', ' ', drug).strip()

    return drug
```

**Update matching logic**:
```python
def calculate_entity_grounding(self, claim_entities, evidence_entities):
    # Normalize all entities
    claim_normalized = {self.normalize_drug_name(e) for e in claim_entities}
    evidence_normalized = {self.normalize_drug_name(e) for e in evidence_entities}

    # Match
    grounded = claim_normalized.intersection(evidence_normalized)
    return len(grounded) / len(claim_normalized) if claim_normalized else 0.0
```

---

### Priority 2: Fuzzy Matching (MEDIUM)

**For partial matches**:
```python
from difflib import SequenceMatcher

def fuzzy_match_entities(claim_entities, evidence_entities, threshold=0.85):
    grounded = 0
    for claim_entity in claim_entities:
        for evidence_entity in evidence_entities:
            similarity = SequenceMatcher(None, claim_entity, evidence_entity).ratio()
            if similarity >= threshold:
                grounded += 1
                break
    return grounded / len(claim_entities) if claim_entities else 0.0
```

---

### Priority 3: Adjust Confidence Weights (LOW)

**Option A**: If EG fails but RP is high, reduce EG weight dynamically

```python
# In calculate_combined_confidence()
if entity_grounding < 0.3 and relation_preservation > 0.8:
    # Reduce EG penalty if relations are strong
    entity_grounding_weight = 0.1
    relation_preservation_weight = 0.5
```

**Option B**: Use minimum threshold for EG to avoid full penalization

```python
entity_grounding = max(entity_grounding, 0.3)  # Minimum 0.3 if any entities extracted
```

---

### Priority 4: Evidence Deduplication (MEDIUM)

**Location**: `core/retrieval/semantic_search.py` → `retrieve()`

**Add deduplication**:
```python
def deduplicate_evidence(evidence: List[Dict]) -> List[Dict]:
    seen_statements = set()
    unique_evidence = []

    for item in evidence:
        # Normalize statement for comparison
        stmt = item["statement"].lower().strip()
        stmt_hash = hash(stmt[:200])  # First 200 chars

        if stmt_hash not in seen_statements:
            seen_statements.add(stmt_hash)
            unique_evidence.append(item)

    return unique_evidence
```

---

### Priority 5: Lower Risk Threshold (LOW)

**Location**: `core/certification/engine.py` → `_assess_risk()`

```python
# Change from:
if confidence < 0.7:
    return "high"

# To:
if confidence < 0.5:  # More lenient
    return "high"
```

---

## Testing

### Test Case: Metformin
```bash
curl -X POST http://localhost:8000/v1/certify \
  -H "Content-Type: application/json" \
  -H "X-API-Key: tl-dev-key-2026" \
  -d '{"claim": "Metformin is used to treat type 2 diabetes.", "domain": "pharma"}'
```

**Expected After Fixes**:
```json
{
  "verdict": "certified",
  "confidence": 0.92,
  "entity_grounding": 1.0,
  "relation_preservation": 1.0,
  "risk_level": "low",
  "requires_expert": false
}
```

---

## Summary

| Issue | Severity | Fix |
|-------|----------|-----|
| Drug name case/salt mismatch | **CRITICAL** | Normalize drug names |
| Entity grounding = 0.0 | **CRITICAL** | Case-insensitive + salt removal |
| Confidence too low | **HIGH** | Fix EG scoring |
| Evidence duplication | **MEDIUM** | Deduplicate by statement |
| High risk threshold | **LOW** | Adjust threshold |

**Action**: Apply Priority 1 fix (drug name normalization) first. This will resolve the Metformin issue and likely fix similar issues for other drugs.
