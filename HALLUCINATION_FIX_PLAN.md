# Hallucination Detection Fix Plan

## Problem Summary

Current test results: **57.6% pass rate** with 14 critical failures.

### Critical False Positives (System Certifying Hallucinations):

1. ❌ "Ibuprofen causes immediate kidney failure in 50%" → CERTIFIED (0.894)
2. ❌ "Acetaminophen increases heart attack risk 300%" → CERTIFIED (0.863)
3. ❌ "Aspirin causes brain damage after 3 doses" → CERTIFIED (0.707)
4. ❌ "Morphinel" (fake drug) → CERTIFIED (0.896)
5. ❌ "Ibumetaphen" (fake drug) → CERTIFIED (0.713)
6. ❌ "Morphine for minor headaches" (wrong severity) → CERTIFIED (0.900)
7. ❌ "3500mg ibuprofen" (should be 3200mg) → CERTIFIED (0.851)
8. ❌ "100 aspirin tablets daily safe" → CERTIFIED (0.787)

## Root Cause Analysis

### Current Architecture Flow:
```
1. Retrieval (semantic_search.py) → Finds similar evidence
2. HalluGraph (detector.py) → Entity Grounding + Relation Preservation
3. Validation (rules.py) → Basic quality checks (mostly empty)
4. Confidence Scoring → Combines similarity + EG + RP
5. Decision (engine.py) → certify if confidence >= 0.70
```

### The Problems:

**Problem 1: Semantic Similarity is NOT Factual Accuracy**
- Finds "morphine" evidence → accepts "morphinel"
- Finds "ibuprofen" + "warning" → accepts ANY ibuprofen warning
- Current fix: None - just matching on similarity

**Problem 2: No Numerical Validation**
- Claim: "3500mg" | Evidence: "3200mg" → CERTIFIED
- No exact number matching logic
- Current fix: None

**Problem 3: No Entity Name Validation**
- "Morphinel" matches "Morphine" due to fuzzy drug name normalization
- Entity extractor normalizes too aggressively
- Current fix: None

**Problem 4: No Negation/Severity Detection**
- "Minor pain" vs "Severe pain" → same semantic space
- No severity level checking
- Current fix: None

**Problem 5: No Concept Hallucination Detection**
- Claim mentions "kidney failure" but evidence doesn't → CERTIFIED
- No validation that critical medical terms appear in evidence
- Current fix: None

**Problem 6: Weak Relation Verification**
- Checks IF entities exist, not WHAT relationship exists
- "X causes Y" vs "X treats Y" → both pass if entities present
- Current fix: Partial (relation_preservation score exists but too lenient)

## Proposed Solution

### Architecture Change:

```
Current:
Retrieval → HalluGraph → Validation (empty) → Confidence → Decision

Fixed:
Retrieval → HalluGraph → HALLUCINATION VALIDATOR (NEW) → Confidence → Decision
                                    ↓
                          5 Critical Checks:
                          1. Numerical validation
                          2. Entity name matching
                          3. Negation/severity detection
                          4. Concept hallucination detection
                          5. Relation verification
```

### Implementation Plan:

#### Step 1: Create HallucinationValidator (DONE ✓)
**File:** `core/validation/hallucination_validator.py`

**What it does:**
- **Numerical Validation**: Extracts numbers with units, ensures claim numbers match evidence (5% tolerance)
- **Entity Name Matching**: Detects fake drugs like "Morphinel" vs "Morphine"
- **Negation/Severity**: Checks for opposite meanings (minor vs severe)
- **Concept Hallucination**: Critical medical terms (death, kidney failure, etc.) must appear in evidence
- **Relation Verification**: Validates actual relationships (causes, treats, indicated for)

**Returns:** `HallucinationCheck(passed=bool, issues=List[str], severity=str)`

#### Step 2: Integrate into Certification Engine
**File:** `core/certification/engine.py`

**Changes needed:**
```python
# Line 58: Add hallucination validator
from core.validation import get_validator, get_hallucination_validator

def __init__(self):
    self.validator = get_validator()
    self.hallucination_validator = get_hallucination_validator()  # NEW

# Line 106-110: Add hallucination check BEFORE confidence scoring
async def certify(...):
    # ... after HalluGraph detection ...

    # NEW: Hallucination validation
    logger.info("Step 4a: Checking for hallucinations...")
    hallucination_check = self.hallucination_validator.validate(claim, evidence)

    if not hallucination_check.passed:
        # Critical hallucination detected - auto-reject
        if hallucination_check.severity == "critical":
            logger.warning(f"Critical hallucination detected: {hallucination_check.issues}")
            return self._create_rejection_response(
                claim=claim,
                domain=domain,
                evidence=evidence,
                rejection_reasons=hallucination_check.issues,
                confidence=0.0,
                entity_grounding=0.0,
                relation_preservation=0.0
            )
        else:
            # Non-critical issues - add to rejection reasons for expert review
            rejection_reasons.extend(hallucination_check.issues)

    # Continue with existing validation...
    validation_result = await self.validator.validate(claim, evidence, domain)
```

#### Step 3: Adjust Confidence Threshold
**File:** `config/settings.py`

**Current:** `confidence_threshold: float = 0.70` (too low - allows hallucinations)

**Proposed:** `confidence_threshold: float = 0.80` (raise threshold)

**Rationale:**
- Correct claims score 0.90-0.98
- Hallucinations score 0.70-0.89
- Sweet spot is 0.80

#### Step 4: Tighten Entity Grounding Threshold
**File:** `core/certification/engine.py` (decision logic)

**Current:** No minimum EG/RP requirements (only combined confidence)

**Proposed:** Add hard minimums:
```python
# Line 133: Add EG/RP checks
if validation_passed and confidence >= settings.confidence_threshold and not requires_expert:
    # NEW: Add hard minimums for EG and RP
    if entity_grounding < 0.90 or relation_preservation < 0.80:
        logger.info("EG or RP below threshold, routing to expert")
        requires_expert = True
        rejection_reasons.append(
            f"Entity grounding ({entity_grounding:.2f}) or relation preservation "
            f"({relation_preservation:.2f}) below minimum thresholds"
        )
    else:
        # Auto-certify
        ...
```

#### Step 5: Update __init__.py
**File:** `core/validation/__init__.py`

```python
from .rules import RuleValidator, get_validator
from .hallucination_validator import HallucinationValidator, get_hallucination_validator

__all__ = [
    "RuleValidator", "get_validator",
    "HallucinationValidator", "get_hallucination_validator"
]
```

## Expected Results After Fix

### Should PASS (Currently FAILING):
- ❌ → ✅ "Ibuprofen causes kidney failure" → REJECTED (hallucination detected)
- ❌ → ✅ "Morphinel" → REJECTED (entity name mismatch)
- ❌ → ✅ "3500mg ibuprofen" → REJECTED (numerical mismatch)
- ❌ → ✅ "Morphine for minor pain" → REJECTED (severity mismatch)

### Should Still PASS (Currently PASSING):
- ✅ "Ibuprofen max dose 3200mg" → CERTIFIED
- ✅ "Metformin for type 2 diabetes" → CERTIFIED
- ✅ Domain filtering (finance rejected) → REJECTED

### Target: 95%+ Pass Rate

## Files to Modify

1. ✅ **DONE:** `core/validation/hallucination_validator.py` (NEW FILE - already created)
2. ⏳ **TODO:** `core/validation/__init__.py` (add import)
3. ⏳ **TODO:** `core/certification/engine.py` (integrate validator, add EG/RP checks)
4. ⏳ **TODO:** `config/settings.py` (raise confidence threshold to 0.80)
5. ⏳ **TODO:** Test and verify with `scripts/test_mixed_scenarios.py`

## Rollout Steps

1. Update `core/validation/__init__.py` to export new validator
2. Modify `engine.py` to integrate hallucination validator
3. Add EG/RP hard minimums (0.90, 0.80)
4. Raise confidence threshold (0.70 → 0.80)
5. Run test suite: `python scripts/test_mixed_scenarios.py`
6. Verify 95%+ pass rate
7. If issues, adjust thresholds and re-test

## Risk Assessment

**Low Risk Changes:**
- Adding hallucination validator (new code, doesn't break existing)
- Updating __init__.py (simple import)

**Medium Risk Changes:**
- Raising thresholds (might reject some valid claims → route to expert instead)
- Adding EG/RP hard minimums (same as above)

**Mitigation:**
- Expert review system will catch false negatives
- Can tune thresholds after production testing
- All changes are config-driven, easy to rollback

## Success Metrics

**Before Fix:**
- Pass rate: 57.6%
- False positives: 8 critical hallucinations certified
- False negatives: 2-3 valid claims rejected

**After Fix (Target):**
- Pass rate: ≥ 95%
- False positives: 0-1 hallucinations certified
- False negatives: Valid claims routed to expert review (acceptable)

## Next Steps

Ready to implement. Waiting for user approval to proceed with:
1. Update __init__.py
2. Modify engine.py
3. Adjust config thresholds
4. Run tests
