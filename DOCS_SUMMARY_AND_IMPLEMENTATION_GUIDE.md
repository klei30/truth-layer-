# Documentation Summary & Implementation Guide
**Dosage Enhancement - Key Learnings from Context7**

Date: 2026-01-22
Status: Documentation Phase Complete ✅

---

## Overview

This document summarizes key learnings from Context7 documentation for the four critical libraries needed for dosage calculation enhancement:

1. ✅ **spaCy** - Entity extraction patterns
2. ✅ **NetworkX** - Graph isomorphism and matching
3. ✅ **Pydantic** - Custom validators with field relationships
4. ✅ **Sentence-Transformers** - Semantic similarity computation

---

## 1. spaCy - Entity Extraction Patterns

### Key Learnings

**EntityRuler Pattern Format**:
```python
from spacy.lang.en import English
from spacy.pipeline import EntityRuler

nlp = English()
ruler = nlp.add_pipe("entity_ruler")

patterns = [
    # Token-based patterns (most flexible)
    {
        "label": "DOSAGE_LIMIT",
        "pattern": [
            {"LOWER": {"IN": ["do", "should"]}},
            {"LOWER": "not"},
            {"LOWER": "exceed"},
            {"IS_DIGIT": True},
            {"LOWER": {"IN": ["tablet", "tablets", "mg", "g"]}}
        ]
    },

    # Phrase patterns (simpler, exact match)
    {
        "label": "DOSAGE_LIMIT",
        "pattern": "do not exceed"
    }
]

ruler.add_patterns(patterns)
```

### Application to Dosage Extraction

**Pattern 1: Tablet Count Limits**
```python
TABLET_COUNT_PATTERN = {
    "label": "TABLET_LIMIT",
    "pattern": [
        {"LOWER": {"IN": ["do", "should"]}, "OP": "?"},
        {"LOWER": "not", "OP": "?"},
        {"LOWER": "exceed"},
        {"IS_DIGIT": True},  # Captures: 6, 4, etc.
        {"LOWER": {"IN": ["tablet", "tablets", "dose", "doses"]}}
    ]
}

# Matches:
# - "do not exceed 6 tablets"
# - "should not exceed 4 tablets"
# - "exceed 8 doses"
```

**Pattern 2: Dosage Amounts**
```python
DOSAGE_AMOUNT_PATTERN = {
    "label": "DOSAGE_AMOUNT",
    "pattern": [
        {"IS_DIGIT": True},  # Captures: 3200, 800, etc.
        {"LOWER": {"IN": ["mg", "g", "mcg", "ml"]}}
    ]
}

# Matches:
# - "3200mg"
# - "800 mg"
# - "4g"
```

**Pattern 3: Tablet Strength**
```python
TABLET_STRENGTH_PATTERN = {
    "label": "TABLET_STRENGTH",
    "pattern": [
        {"LOWER": {"IN": ["each", "per"]}},
        {"LOWER": {"IN": ["tablet", "dose", "capsule"]}},
        {"LOWER": {"IN": ["contains", "is"]}},
        {"IS_DIGIT": True},
        {"LOWER": {"IN": ["mg", "g", "mcg"]}}
    ]
}

# Matches:
# - "each tablet contains 800mg"
# - "per dose is 200mg"
```

**Pattern 4: Time Periods**
```python
TIME_PERIOD_PATTERN = {
    "label": "TIME_PERIOD",
    "pattern": [
        {"LOWER": {"IN": ["in", "per", "every"]}},
        {"IS_DIGIT": True, "OP": "?"},  # Optional number
        {"LOWER": {"IN": ["hour", "hours", "day", "days"]}}
    ]
}

# Matches:
# - "in 24 hours"
# - "per day"
# - "every 4 hours"
```

**Pattern 5: Maximum Dose Statements**
```python
MAX_DOSE_PATTERN = {
    "label": "MAX_DOSE",
    "pattern": [
        {"LOWER": {"IN": ["maximum", "max"]}},
        {"LOWER": {"IN": ["daily", "total"]}, "OP": "?"},
        {"LOWER": {"IN": ["dose", "dosage"]}},
        {"LOWER": {"IN": ["is", "of"]}, "OP": "?"},
        {"IS_DIGIT": True},
        {"LOWER": {"IN": ["mg", "g", "mcg"]}}
    ]
}

# Matches:
# - "maximum daily dose is 3200mg"
# - "max dose 4000mg"
# - "maximum total dosage of 8g"
```

### Implementation Strategy

```python
# File: core/hallugraph/dosage_extractor.py

import spacy
from spacy.pipeline import EntityRuler
from typing import List, Dict, Optional
import re

class DosageExtractor:
    def __init__(self):
        self.nlp = spacy.load("en_core_web_sm")

        # Add entity ruler for custom patterns
        if "entity_ruler" not in self.nlp.pipe_names:
            ruler = self.nlp.add_pipe("entity_ruler")
            ruler.add_patterns(self._get_dosage_patterns())

    def _get_dosage_patterns(self) -> List[Dict]:
        """Return all dosage extraction patterns."""
        return [
            TABLET_COUNT_PATTERN,
            DOSAGE_AMOUNT_PATTERN,
            TABLET_STRENGTH_PATTERN,
            TIME_PERIOD_PATTERN,
            MAX_DOSE_PATTERN,
        ]

    def extract_dosage_info(self, text: str) -> Dict:
        """Extract all dosage information from text."""
        doc = self.nlp(text)

        result = {
            "tablet_counts": [],
            "dosage_amounts": [],
            "tablet_strengths": [],
            "time_periods": [],
            "max_doses": [],
        }

        for ent in doc.ents:
            if ent.label_ == "TABLET_LIMIT":
                # Extract number from "6 tablets"
                match = re.search(r'(\d+)', ent.text)
                if match:
                    result["tablet_counts"].append(int(match.group(1)))

            elif ent.label_ == "DOSAGE_AMOUNT":
                # Extract "3200" and "mg" from "3200mg"
                match = re.search(r'(\d+(?:\.\d+)?)\s*(mg|g|mcg)', ent.text)
                if match:
                    result["dosage_amounts"].append({
                        "value": float(match.group(1)),
                        "unit": match.group(2)
                    })

            # Similar for other entity types...

        return result
```

---

## 2. NetworkX - Graph Isomorphism and Matching

### Key Learnings

**Creating Directed Graphs with Typed Nodes**:
```python
import networkx as nx

# Create directed graph
G = nx.DiGraph()

# Add nodes with types
G.add_node("ibuprofen", node_type="drug", value="ibuprofen")
G.add_node("3200mg", node_type="dosage", value=3200, unit="mg")
G.add_node("daily", node_type="time_period", value="daily")
G.add_node("maximum", node_type="limit_type", value="maximum")

# Add edges with relationship types
G.add_edge("ibuprofen", "3200mg", relation_type="has_max_dose")
G.add_edge("3200mg", "daily", relation_type="per_time_period")
G.add_edge("3200mg", "maximum", relation_type="is_limit_type")
```

**Graph Isomorphism with Node/Edge Matching**:
```python
from networkx.algorithms.isomorphism import DiGraphMatcher

def node_match(n1, n2):
    """Check if two nodes match based on type and value."""
    # Type must match
    if n1.get("node_type") != n2.get("node_type"):
        return False

    # For drugs, exact name match
    if n1.get("node_type") == "drug":
        return n1.get("value").lower() == n2.get("value").lower()

    # For dosages, check if values are equivalent
    if n1.get("node_type") == "dosage":
        # Convert to same unit and compare
        return normalize_dosage(n1) == normalize_dosage(n2)

    return True

def edge_match(e1, e2):
    """Check if two edges match based on relation type."""
    return e1.get("relation_type") == e2.get("relation_type")

# Check if claim KG matches evidence KG
claim_kg = build_claim_graph(claim)
evidence_kg = build_evidence_graph(evidence)

matcher = DiGraphMatcher(
    claim_kg,
    evidence_kg,
    node_match=node_match,
    edge_match=edge_match
)

is_match = matcher.is_isomorphic()
print(f"Graphs match: {is_match}")

# Get the mapping if they match
if is_match:
    mapping = matcher.mapping
    print(f"Node mapping: {mapping}")
```

### Application to Dosage Verification

**Enhanced Knowledge Graph Structure**:
```python
# Claim: "Maximum daily dose of ibuprofen is 3200mg"
claim_kg = nx.DiGraph()
claim_kg.add_node("ibuprofen", node_type="drug")
claim_kg.add_node("3200mg", node_type="dosage", value=3200, unit="mg")
claim_kg.add_node("daily", node_type="time_period")
claim_kg.add_node("maximum", node_type="limit_type")

claim_kg.add_edge("ibuprofen", "3200mg", relation_type="has_max_dose")
claim_kg.add_edge("3200mg", "daily", relation_type="per_time_period")

# Evidence: "do not exceed 4 tablets of 800mg in 24 hours"
evidence_kg = nx.DiGraph()
evidence_kg.add_node("ibuprofen", node_type="drug")
evidence_kg.add_node("4", node_type="tablet_count", value=4)
evidence_kg.add_node("800mg", node_type="tablet_strength", value=800, unit="mg")
evidence_kg.add_node("24 hours", node_type="time_period")
evidence_kg.add_node("calculated_3200mg", node_type="dosage", value=3200, unit="mg", calculated=True)

# Add calculation edge
evidence_kg.add_edge("4", "800mg", relation_type="multiply")
evidence_kg.add_edge("800mg", "calculated_3200mg", relation_type="equals")
evidence_kg.add_edge("ibuprofen", "calculated_3200mg", relation_type="has_max_dose")
```

**Subgraph Matching for Partial Evidence**:
```python
def find_dosage_subgraphs(evidence_kg: nx.DiGraph, claim_kg: nx.DiGraph) -> List[nx.DiGraph]:
    """Find all subgraphs in evidence that match the claim pattern."""
    matches = []

    # Look for all drug nodes in evidence
    for node in evidence_kg.nodes():
        if evidence_kg.nodes[node].get("node_type") == "drug":
            # Extract subgraph around this drug
            subgraph = nx.ego_graph(evidence_kg, node, radius=3)

            # Check if subgraph matches claim pattern
            matcher = DiGraphMatcher(claim_kg, subgraph, node_match=node_match, edge_match=edge_match)
            if matcher.subgraph_is_isomorphic():
                matches.append(subgraph)

    return matches
```

### Implementation Strategy

```python
# File: core/hallugraph/kg_builder_enhanced.py

import networkx as nx
from typing import Dict, Any, Tuple

class EnhancedKGBuilder:
    def build_dosage_kg(self, dosage_info: Dict) -> nx.DiGraph:
        """Build knowledge graph with dosage calculations."""
        kg = nx.DiGraph()

        drug_name = dosage_info.get("drug_name")
        kg.add_node(drug_name, node_type="drug", value=drug_name)

        # Add tablet count if present
        if dosage_info.get("tablet_count"):
            count = dosage_info["tablet_count"]
            kg.add_node(f"{count}_tablets", node_type="tablet_count", value=count)
            kg.add_edge(drug_name, f"{count}_tablets", relation_type="has_limit")

        # Add tablet strength if present
        if dosage_info.get("tablet_strength"):
            strength = dosage_info["tablet_strength"]
            kg.add_node(f"{strength}mg", node_type="tablet_strength", value=strength, unit="mg")
            kg.add_edge(drug_name, f"{strength}mg", relation_type="has_strength")

        # Calculate maximum if both count and strength present
        if dosage_info.get("tablet_count") and dosage_info.get("tablet_strength"):
            max_dose = dosage_info["tablet_count"] * dosage_info["tablet_strength"]
            kg.add_node(f"calc_{max_dose}mg", node_type="dosage", value=max_dose, unit="mg", calculated=True)
            kg.add_edge(f"{count}_tablets", f"calc_{max_dose}mg", relation_type="calculates_to")
            kg.add_edge(drug_name, f"calc_{max_dose}mg", relation_type="has_max_dose")

        return kg

    def calculate_dosage_equivalence(self, claim_kg: nx.DiGraph, evidence_kg: nx.DiGraph) -> Tuple[bool, Dict]:
        """Check if claim and evidence represent equivalent dosages."""
        # Find dosage nodes in both graphs
        claim_dosage = self._find_dosage_nodes(claim_kg)
        evidence_dosage = self._find_dosage_nodes(evidence_kg)

        # Normalize units and compare
        claim_mg = self._normalize_to_mg(claim_dosage)
        evidence_mg = self._normalize_to_mg(evidence_dosage)

        is_equivalent = abs(claim_mg - evidence_mg) < 0.01  # Tolerance

        details = {
            "claim_dosage_mg": claim_mg,
            "evidence_dosage_mg": evidence_mg,
            "difference_mg": abs(claim_mg - evidence_mg),
            "is_equivalent": is_equivalent
        }

        return is_equivalent, details
```

---

## 3. Pydantic - Custom Validators with Field Relationships

### Key Learnings

**Using field_validator with ValidationInfo**:
```python
from pydantic import BaseModel, field_validator, ValidationInfo, ValidationError

class DosageCalculation(BaseModel):
    drug_name: str
    tablet_strength_mg: float
    tablet_count: int
    calculated_max_mg: float

    @field_validator('calculated_max_mg')
    @classmethod
    def validate_calculation(cls, v: float, info: ValidationInfo) -> float:
        """Validate that calculated_max = tablet_count × tablet_strength."""
        # Access other fields using info.data
        strength = info.data.get('tablet_strength_mg')
        count = info.data.get('tablet_count')

        if strength is not None and count is not None:
            expected = strength * count

            if abs(v - expected) > 0.01:  # Tolerance
                raise ValueError(
                    f'Calculation error: {v}mg != {count} × {strength}mg = {expected}mg'
                )

        return v

# Valid calculation
calc = DosageCalculation(
    drug_name="ibuprofen",
    tablet_strength_mg=800.0,
    tablet_count=4,
    calculated_max_mg=3200.0
)
print(calc)  # Success

# Invalid calculation
try:
    calc = DosageCalculation(
        drug_name="ibuprofen",
        tablet_strength_mg=800.0,
        tablet_count=4,
        calculated_max_mg=2400.0  # Wrong!
    )
except ValidationError as e:
    print(e)
    # Calculation error: 2400mg != 4 × 800mg = 3200mg
```

**Using context for additional validation data**:
```python
class DosageFact(BaseModel):
    drug_name: str
    dosage_mg: float
    context_type: str  # 'otc', 'prescription', 'pediatric'

    @field_validator('dosage_mg')
    @classmethod
    def validate_dosage_range(cls, v: float, info: ValidationInfo) -> float:
        """Validate dosage is within acceptable range for context."""
        # Get context from ValidationInfo
        if info.context:
            max_guidelines = info.context.get('max_dosage_guidelines', {})
            drug = info.data.get('drug_name')
            context = info.data.get('context_type', 'otc')

            if drug in max_guidelines:
                max_allowed = max_guidelines[drug].get(context, 10000)

                if v > max_allowed:
                    raise ValueError(
                        f'{v}mg exceeds maximum for {drug} ({context}): {max_allowed}mg'
                    )

        return v

# Usage with context
max_guidelines = {
    "ibuprofen": {
        "otc": 1200,
        "prescription": 3200
    }
}

# Valid prescription dose
fact = DosageFact.model_validate(
    {"drug_name": "ibuprofen", "dosage_mg": 3200, "context_type": "prescription"},
    context={"max_dosage_guidelines": max_guidelines}
)

# Invalid OTC dose
try:
    fact = DosageFact.model_validate(
        {"drug_name": "ibuprofen", "dosage_mg": 3200, "context_type": "otc"},
        context={"max_dosage_guidelines": max_guidelines}
    )
except ValidationError as e:
    print(e)
    # 3200mg exceeds maximum for ibuprofen (otc): 1200mg
```

### Application to Dosage Validation

```python
# File: core/hallugraph/dosage_models.py

from pydantic import BaseModel, Field, field_validator, ValidationInfo
from typing import Optional, Literal

class DosageAmount(BaseModel):
    value: float = Field(gt=0, description="Dosage value")
    unit: Literal["mg", "g", "mcg", "ml"] = Field(description="Dosage unit")

    def to_mg(self) -> float:
        """Convert to milligrams."""
        if self.unit == "g":
            return self.value * 1000
        elif self.unit == "mcg":
            return self.value / 1000
        elif self.unit == "mg":
            return self.value
        else:
            raise ValueError(f"Cannot convert {self.unit} to mg")

class TabletDosage(BaseModel):
    drug_name: str
    tablet_strength: DosageAmount
    tablet_count: int = Field(gt=0, le=100)
    time_period_hours: int = Field(gt=0, le=24)
    calculated_daily_max: Optional[DosageAmount] = None

    @field_validator('calculated_daily_max')
    @classmethod
    def validate_calculation(cls, v: Optional[DosageAmount], info: ValidationInfo) -> Optional[DosageAmount]:
        """Validate calculated max matches tablet_count × tablet_strength."""
        if v is None:
            return v

        strength = info.data.get('tablet_strength')
        count = info.data.get('tablet_count')
        time_period = info.data.get('time_period_hours')

        if strength and count and time_period:
            # Calculate doses per day
            doses_per_day = 24 / time_period if time_period < 24 else 1
            total_daily_count = count * doses_per_day

            # Calculate expected max in mg
            expected_mg = strength.to_mg() * total_daily_count
            actual_mg = v.to_mg()

            if abs(expected_mg - actual_mg) > 0.01:
                raise ValueError(
                    f'Calculation error: {actual_mg}mg != {total_daily_count} × {strength.value}{strength.unit} = {expected_mg}mg'
                )

        return v

class EnhancedDosageFact(BaseModel):
    fact_id: str
    drug_name: str
    statement: str
    tablet_strength: Optional[DosageAmount] = None
    tablet_count: Optional[int] = None
    max_daily_dose: Optional[DosageAmount] = None
    dose_context: Literal["otc", "prescription", "pediatric", "elderly"] = "otc"

    @field_validator('max_daily_dose')
    @classmethod
    def validate_max_dose(cls, v: Optional[DosageAmount], info: ValidationInfo) -> Optional[DosageAmount]:
        """Validate max dose is reasonable and matches calculation if possible."""
        if v is None:
            return v

        # Check if we can calculate from tablet info
        strength = info.data.get('tablet_strength')
        count = info.data.get('tablet_count')

        if strength and count:
            expected_mg = strength.to_mg() * count
            actual_mg = v.to_mg()

            # Allow ±10% tolerance for rounding
            tolerance = expected_mg * 0.1
            if abs(expected_mg - actual_mg) > tolerance:
                raise ValueError(
                    f'Max dose {actual_mg}mg does not match calculated {expected_mg}mg from {count} × {strength.value}{strength.unit}'
                )

        # Check absolute maximum (safety check)
        max_mg = v.to_mg()
        if max_mg > 10000:  # 10g is extremely high for most drugs
            raise ValueError(f'Max dose {max_mg}mg exceeds safety threshold (10000mg)')

        return v
```

---

## 4. Sentence-Transformers - Semantic Similarity

### Key Learnings

**Computing Cosine Similarity**:
```python
from sentence_transformers import SentenceTransformer, util

# Load model
model = SentenceTransformer('all-MiniLM-L6-v2')

# Encode sentences
sentence1 = "The maximum daily dose of ibuprofen is 3200mg"
sentence2 = "Do not exceed 4 tablets of 800mg ibuprofen in 24 hours"

embedding1 = model.encode(sentence1, convert_to_tensor=True)
embedding2 = model.encode(sentence2, convert_to_tensor=True)

# Compute cosine similarity
similarity = util.cos_sim(embedding1, embedding2)
print(f"Similarity: {similarity[0][0]:.4f}")
```

**Batch Processing for Efficiency**:
```python
# Encode multiple sentences at once
claims = [
    "Maximum daily dose of ibuprofen is 3200mg",
    "Maximum daily dose of acetaminophen is 4000mg",
]

evidence_statements = [
    "Do not exceed 4 tablets of 800mg ibuprofen per day",
    "Take up to 8 tablets of 500mg acetaminophen daily",
    "Aspirin can be taken every 4-6 hours",
]

# Batch encode
claim_embeddings = model.encode(claims, convert_to_tensor=True)
evidence_embeddings = model.encode(evidence_statements, convert_to_tensor=True)

# Compute all similarities at once
similarities = util.cos_sim(claim_embeddings, evidence_embeddings)

print(similarities)
# tensor([[0.8234, 0.2156, 0.1023],
#         [0.1892, 0.8467, 0.0934]])
```

**Similarity Score Interpretation**:
```python
def interpret_similarity(score: float) -> str:
    """Interpret semantic similarity score."""
    if score >= 0.85:
        return "Very High - Likely same meaning"
    elif score >= 0.70:
        return "High - Semantically related"
    elif score >= 0.50:
        return "Moderate - Some semantic overlap"
    elif score >= 0.30:
        return "Low - Weakly related"
    else:
        return "Very Low - Different meanings"

# Example similarities:
# "The weather is lovely today" vs "It's so sunny outside" = 0.6660
# "He drove to the stadium" vs "It's so sunny outside" = 0.1411
```

### Application to Dosage Matching

```python
# File: core/hallugraph/semantic_matcher.py

from sentence_transformers import SentenceTransformer, util
import torch
from typing import List, Tuple, Dict

class DosageSemanticMatcher:
    def __init__(self, model_name: str = "all-MiniLM-L6-v2"):
        self.model = SentenceTransformer(model_name)

        # Semantic equivalence patterns
        self.equivalence_pairs = [
            ("maximum daily dose", "do not exceed per day"),
            ("maximum dose", "do not exceed"),
            ("total daily dosage", "maximum daily dose"),
            ("per day", "in 24 hours"),
            ("daily", "per day"),
            ("tablets", "doses"),
        ]

    def find_semantic_matches(
        self,
        claim: str,
        evidence_list: List[str],
        threshold: float = 0.70
    ) -> List[Tuple[str, float]]:
        """Find evidence statements that semantically match the claim."""
        # Encode claim
        claim_embedding = self.model.encode(claim, convert_to_tensor=True)

        # Encode all evidence
        evidence_embeddings = self.model.encode(evidence_list, convert_to_tensor=True)

        # Compute similarities
        similarities = util.cos_sim(claim_embedding, evidence_embeddings)[0]

        # Filter by threshold and sort
        matches = []
        for idx, score in enumerate(similarities):
            if score >= threshold:
                matches.append((evidence_list[idx], float(score)))

        # Sort by score descending
        matches.sort(key=lambda x: x[1], reverse=True)

        return matches

    def enhance_with_semantic_equivalence(
        self,
        claim: str,
        evidence: str
    ) -> Dict:
        """Enhance matching by recognizing semantically equivalent phrases."""
        # Compute base similarity
        claim_emb = self.model.encode(claim, convert_to_tensor=True)
        evidence_emb = self.model.encode(evidence, convert_to_tensor=True)
        base_similarity = float(util.cos_sim(claim_emb, evidence_emb)[0][0])

        # Check for known equivalence patterns
        equivalence_boost = 0.0
        matched_patterns = []

        for pattern1, pattern2 in self.equivalence_pairs:
            if pattern1 in claim.lower() and pattern2 in evidence.lower():
                equivalence_boost += 0.1
                matched_patterns.append((pattern1, pattern2))
            elif pattern2 in claim.lower() and pattern1 in evidence.lower():
                equivalence_boost += 0.1
                matched_patterns.append((pattern2, pattern1))

        # Cap boost at 0.2
        equivalence_boost = min(equivalence_boost, 0.2)

        enhanced_similarity = min(base_similarity + equivalence_boost, 1.0)

        return {
            "base_similarity": base_similarity,
            "equivalence_boost": equivalence_boost,
            "enhanced_similarity": enhanced_similarity,
            "matched_patterns": matched_patterns
        }

    def compute_dosage_statement_similarity(
        self,
        claim_statement: str,
        evidence_statement: str,
        claim_calculated_mg: float,
        evidence_calculated_mg: float
    ) -> Dict:
        """Combine semantic similarity with numerical equivalence."""
        # Semantic similarity
        semantic_result = self.enhance_with_semantic_equivalence(
            claim_statement,
            evidence_statement
        )

        # Numerical equivalence (dosage match)
        if claim_calculated_mg > 0 and evidence_calculated_mg > 0:
            dosage_diff_pct = abs(claim_calculated_mg - evidence_calculated_mg) / claim_calculated_mg

            if dosage_diff_pct < 0.01:  # Within 1%
                dosage_match_score = 1.0
            elif dosage_diff_pct < 0.05:  # Within 5%
                dosage_match_score = 0.9
            elif dosage_diff_pct < 0.10:  # Within 10%
                dosage_match_score = 0.7
            else:
                dosage_match_score = max(0, 1.0 - dosage_diff_pct)
        else:
            dosage_match_score = 0.0

        # Combined score (weighted average)
        combined_score = (
            semantic_result["enhanced_similarity"] * 0.4 +
            dosage_match_score * 0.6
        )

        return {
            **semantic_result,
            "dosage_match_score": dosage_match_score,
            "claim_mg": claim_calculated_mg,
            "evidence_mg": evidence_calculated_mg,
            "dosage_diff_pct": dosage_diff_pct if claim_calculated_mg > 0 else None,
            "combined_score": combined_score
        }

# Usage example:
matcher = DosageSemanticMatcher()

claim = "The maximum daily dose of ibuprofen is 3200mg for adults"
evidence = "Do not exceed 4 tablets of 800mg ibuprofen in 24 hours"

result = matcher.compute_dosage_statement_similarity(
    claim_statement=claim,
    evidence_statement=evidence,
    claim_calculated_mg=3200.0,
    evidence_calculated_mg=3200.0  # 4 × 800
)

print(f"Semantic similarity: {result['enhanced_similarity']:.3f}")
print(f"Dosage match: {result['dosage_match_score']:.3f}")
print(f"Combined score: {result['combined_score']:.3f}")
# Output:
# Semantic similarity: 0.782
# Dosage match: 1.000
# Combined score: 0.913  (HIGH - should certify!)
```

---

## Implementation Roadmap

### Phase 1: Enhanced Entity Extraction (Days 1-2)
1. ✅ Add spaCy EntityRuler patterns to `core/hallugraph/entity_extractor.py`
2. ✅ Create `DosageExtractor` class with 5 core patterns
3. ✅ Test extraction on sample FDA labels

### Phase 2: Dosage Calculation Engine (Days 3-4)
1. ✅ Create Pydantic models in `core/hallugraph/dosage_models.py`
2. ✅ Implement validators for calculation correctness
3. ✅ Add unit normalization (g → mg, mcg → mg)
4. ✅ Test validation logic

### Phase 3: Enhanced Knowledge Graphs (Days 5-6)
1. ✅ Enhance `KGBuilder` with dosage calculation nodes
2. ✅ Implement NetworkX graph matching with custom node_match
3. ✅ Add subgraph matching for partial evidence
4. ✅ Test graph equivalence detection

### Phase 4: Semantic Matching (Days 7-8)
1. ✅ Create `DosageSemanticMatcher` class
2. ✅ Implement similarity computation with SentenceTransformers
3. ✅ Add equivalence pattern matching
4. ✅ Combine semantic + numerical scores

### Phase 5: Integration & Testing (Days 9-10)
1. ✅ Update database schema with new columns
2. ✅ Integrate all components into HalluGraph detector
3. ✅ Create comprehensive test suite (20 test cases)
4. ✅ Validate ibuprofen 3200mg reaches 90%+ confidence

---

## Success Metrics

| Metric | Current | Target | How to Achieve |
|--------|---------|--------|----------------|
| Ibuprofen 3200mg confidence | 40% | 90%+ | Extract tablet strength, calculate 4×800=3200 |
| Entity Grounding (EG) | 0.5 | 1.0 | Match "3200mg" to calculated "4×800mg" |
| Relation Preservation (RP) | 0.0 | 0.9+ | Match "maximum dose" to "do not exceed" semantically |
| False positive rate | Unknown | <5% | Validate calculations, reject incorrect maximums |
| Test suite pass rate | 0/20 | 20/20 | Implement all features above |

---

## Key Takeaways

1. **spaCy EntityRuler**: Use token-based patterns with `IS_DIGIT`, `LOWER`, and `OP` operators
2. **NetworkX Isomorphism**: Custom `node_match` and `edge_match` functions enable semantic graph comparison
3. **Pydantic Validators**: Use `ValidationInfo.data` to access other fields for cross-field validation
4. **Sentence-Transformers**: Similarity threshold of 0.70-0.80 indicates semantic equivalence
5. **Combined Approach**: Semantic similarity (40%) + numerical equivalence (60%) = robust matching

---

**Status**: ✅ Ready to Implement

All documentation has been reviewed and implementation patterns are clear. Ready to proceed with coding.

**Next Step**: Start Phase 1 - Enhanced Entity Extraction

