"""
Hallucination Validator - Detects fabricated or incorrect claims

Addresses critical issues:
1. Exact numerical validation - Don't accept 3500mg when data says 3200mg
2. Entity name matching - "Morphinel" ≠ "Morphine"
3. Negation/severity detection - "Minor" ≠ "Severe"
4. Hallucination detection - If claim says "kidney failure" but evidence doesn't, reject
5. Relation verification - Verify the ACTUAL relationship, not just entity presence
"""
import re
from typing import List, Dict, Any, Set, Tuple
from loguru import logger
from dataclasses import dataclass


@dataclass
class HallucinationCheck:
    """Result of hallucination validation."""
    passed: bool
    issues: List[str]
    severity: str  # "critical", "high", "medium", "low"


class HallucinationValidator:
    """
    Validates claims against evidence to detect hallucinations and fabrications.
    """

    # Critical medical terms that must match exactly in evidence
    CRITICAL_TERMS = {
        "death", "fatal", "lethal", "kill", "deadly",
        "cancer", "tumor", "malignant", "carcinoma",
        "failure", "kidney failure", "liver failure", "heart failure", "organ failure",
        "stroke", "heart attack", "cardiac arrest", "myocardial infarction",
        "coma", "brain damage", "brain injury",
        "paralysis", "permanent damage", "irreversible",
        "overdose", "poisoning", "toxicity",
        "immediate", "instant", "rapid",  # Exaggerated timeframes
    }

    # Percentage claims are suspicious if too specific
    SUSPICIOUS_PERCENTAGE_PATTERN = r'\d{2,3}%'  # 50%, 100%, 300% etc.

    # Severity levels (ordered from least to most severe)
    SEVERITY_LEVELS = ["minor", "mild", "moderate", "significant", "severe", "life-threatening"]

    # Negation words
    NEGATIONS = {
        "not", "no", "never", "none", "without", "neither", "nor",
        "cannot", "can't", "won't", "don't", "doesn't", "shouldn't",
        "avoid", "contraindicated", "prohibited"
    }

    def __init__(self):
        logger.info("HallucinationValidator initialized")

    def validate(self, claim: str, evidence: List[Dict[str, Any]]) -> HallucinationCheck:
        """
        Main validation entry point.

        Returns:
            HallucinationCheck with passed status and list of issues
        """
        issues = []
        severity = "low"
        has_numerical_mismatch = False
        has_fake_drug = False
        has_hallucinated_concept = False
        has_percentage_fabrication = False

        # Extract evidence text
        evidence_texts = [e.get("statement", "") for e in evidence]
        combined_evidence = " ".join(evidence_texts).lower()
        claim_lower = claim.lower()

        # 1. Numerical validation (CRITICAL - exact numbers matter)
        numerical_issues = self._validate_numbers(claim, evidence_texts)
        if numerical_issues:
            issues.extend(numerical_issues)
            has_numerical_mismatch = True

        # 2. Entity name validation (drug names must match exactly)
        entity_issues = self._validate_entity_names(claim, evidence)
        if entity_issues:
            issues.extend(entity_issues)
            # Check if it's a fabricated drug (contains "fabricated" or "Unrecognized")
            for issue in entity_issues:
                if "fabricated" in issue.lower() or "unrecognized" in issue.lower() or "suspicious" in issue.lower():
                    has_fake_drug = True

        # 3. Negation/severity detection (HIGH but not always critical)
        negation_issues = self._validate_negations_and_severity(claim_lower, combined_evidence)
        if negation_issues:
            issues.extend(negation_issues)
            # Severity mismatches are high priority but not auto-reject

        # 4. Hallucination detection (CRITICAL - fabricated medical claims)
        hallucination_issues = self._detect_hallucinated_concepts(claim_lower, combined_evidence)
        if hallucination_issues:
            issues.extend(hallucination_issues)
            has_hallucinated_concept = True

        # 4.5. Check for suspicious percentage claims (CRITICAL - often fabrications)
        percentage_issues = self._check_percentage_claims(claim, combined_evidence)
        if percentage_issues:
            issues.extend(percentage_issues)
            has_percentage_fabrication = True

        # 5. Relation verification (HIGH - important but may need expert review)
        relation_issues = self._validate_relations(claim, evidence_texts)
        if relation_issues:
            issues.extend(relation_issues)

        # Determine severity based on type of issues found
        if has_numerical_mismatch or has_fake_drug or has_hallucinated_concept or has_percentage_fabrication:
            # These are clear fabrications - auto-reject
            severity = "critical"
        elif len(issues) > 0:
            # Other issues - route to expert review
            severity = "high"

        passed = len(issues) == 0
        return HallucinationCheck(passed=passed, issues=issues, severity=severity)

    def _extract_numbers(self, text: str) -> List[Tuple[float, str]]:
        """
        Extract numbers with units from text.

        Returns:
            List of (number, unit) tuples, e.g., [(3200, "mg"), (4, "tablets")]
        """
        # Pattern: number (with optional comma/decimal) followed by optional space and unit
        pattern = r'(\d+(?:[,\.]\d+)?)\s*([a-zA-Z]+)?'
        matches = re.findall(pattern, text)

        results = []
        for num_str, unit in matches:
            try:
                # Remove commas
                num_str = num_str.replace(',', '')
                num = float(num_str)
                unit = unit.lower() if unit else ""
                results.append((num, unit))
            except ValueError:
                continue

        return results

    def _validate_numbers(self, claim: str, evidence_texts: List[str]) -> List[str]:
        """
        Validate that numerical values in claim match evidence.

        Issue #1: Exact numerical validation
        """
        issues = []

        claim_numbers = self._extract_numbers(claim)
        if not claim_numbers:
            return issues

        # Extract all numbers from evidence
        evidence_numbers = []
        for text in evidence_texts:
            evidence_numbers.extend(self._extract_numbers(text))

        # For each number in claim, check if it exists in evidence (with same unit)
        for claim_num, claim_unit in claim_numbers:
            # Skip small numbers (likely not dosages)
            if claim_num < 10 and claim_unit not in ["mg", "g", "ml", "mcg"]:
                continue

            # Look for matching number with same unit in evidence
            tolerance = 0.05  # 5% tolerance for minor variations
            matched = False

            for ev_num, ev_unit in evidence_numbers:
                # Same unit and close value
                if claim_unit == ev_unit:
                    if abs(claim_num - ev_num) / max(ev_num, 1) <= tolerance:
                        matched = True
                        break

            if not matched and claim_unit in ["mg", "g", "ml", "mcg", "tablets", "doses"]:
                issues.append(
                    f"Numerical claim mismatch: Claim mentions {claim_num}{claim_unit} "
                    f"but evidence does not support this exact value"
                )

        return issues

    def _validate_entity_names(self, claim: str, evidence: List[Dict[str, Any]]) -> List[str]:
        """
        Validate that drug names in claim match exactly in evidence.

        Issue #2: Entity name matching - "Morphinel" ≠ "Morphine"
        """
        issues = []

        # Extract drug names from evidence
        evidence_drugs = set()
        for e in evidence:
            drug_name = e.get("drug_name", "")
            if drug_name:
                evidence_drugs.add(drug_name.lower())

        # Known real drug names (defined first)
        known_drugs = {
            "ibuprofen", "acetaminophen", "aspirin", "morphine", "alprazolam",
            "metformin", "atorvastatin", "tramadol", "omeprazole", "celecoxib",
            "glipizide", "gabapentin", "sertraline", "amoxicillin", "hydrocodone",
            "fentanyl", "oxycodone", "codeine", "naproxen"
        }

        # Look for potential drug names in claim (capitalized words, medical terms)
        # Pattern: word ending in common drug suffixes - be SPECIFIC to avoid false positives
        drug_patterns = [
            # Strong drug suffixes (high confidence these are drug names)
            r'\b([A-Z][a-z]+(?:mycin|cillin|zole|pril|statin|codone|caine))\b',
            # Common drug endings (but only if capitalized to avoid false positives)
            r'\b([A-Z][a-z]+(?:ine|phen|morph|pine))\b',
            # Fake drug patterns (ending in nel, el that are uncommon)
            r'\b([A-Z][a-z]+(?:nel))\b',
        ]

        claim_drugs = set()
        for pattern in drug_patterns:
            matches = re.findall(pattern, claim)  # Case-sensitive to reduce false positives
            claim_drugs.update(m.lower() for m in matches)

        # Also explicitly check for known drug names (case-insensitive)
        known_drug_pattern = r'\b(' + '|'.join(known_drugs) + r')\b'
        known_matches = re.findall(known_drug_pattern, claim.lower())
        claim_drugs.update(known_matches)

        # Check each potential drug name in claim
        for claim_drug in claim_drugs:
            # Skip very short words
            if len(claim_drug) < 4:
                continue

            # If it looks like a real drug name
            if claim_drug in known_drugs:
                # Check if in evidence
                matched = any(claim_drug in ev_drug for ev_drug in evidence_drugs)
                if not matched and evidence_drugs:  # Only flag if we have evidence
                    issues.append(
                        f"Drug name mismatch: Claim mentions '{claim_drug}' but no matching drug in evidence"
                    )
            else:
                # Unknown drug name - check if it's a typo/fabrication
                for ev_drug in evidence_drugs:
                    # If claim drug is very similar but not exact match, flag as potential hallucination
                    if self._is_similar_but_not_exact(claim_drug, ev_drug):
                        issues.append(
                            f"Suspicious drug name: '{claim_drug}' in claim resembles '{ev_drug}' "
                            f"in evidence but is not an exact match (potential fabrication)"
                        )
                        break
                else:
                    # No similar match found - might be completely fabricated
                    # But only flag if it really looks like a drug name (ends in drug suffix)
                    if any(claim_drug.endswith(suffix) for suffix in ['ine', 'ol', 'am', 'cin', 'nel', 'el']):
                        issues.append(
                            f"Unrecognized drug name: '{claim_drug}' appears to be fabricated (not in evidence)"
                        )

        return issues

    def _is_similar_but_not_exact(self, word1: str, word2: str) -> bool:
        """
        Check if two words are similar but not exact matches.
        Used to detect "morphinel" vs "morphine" type fabrications.
        """
        # If exact match or substring, not suspicious
        if word1 == word2 or word1 in word2 or word2 in word1:
            return False

        # Check if they share a common prefix (4+ chars)
        min_len = min(len(word1), len(word2))
        if min_len >= 4:
            prefix_match = sum(1 for i in range(min_len) if word1[i] == word2[i])
            if prefix_match >= 4:  # Shares 4+ initial characters
                return True

        return False

    def _validate_negations_and_severity(self, claim_lower: str, evidence_lower: str) -> List[str]:
        """
        Detect mismatched negations and severity levels.

        Issue #3: Negation/severity detection - "Minor" ≠ "Severe"
        """
        issues = []

        # Check for severity mismatches
        claim_severity = None
        evidence_severity = None

        for severity in self.SEVERITY_LEVELS:
            if severity in claim_lower:
                claim_severity = severity
            if severity in evidence_lower:
                evidence_severity = severity

        if claim_severity and evidence_severity:
            claim_idx = self.SEVERITY_LEVELS.index(claim_severity)
            evidence_idx = self.SEVERITY_LEVELS.index(evidence_severity)

            # If claim says more severe but evidence says less severe (or vice versa)
            if abs(claim_idx - evidence_idx) >= 3:  # 3+ levels apart
                issues.append(
                    f"Severity mismatch: Claim describes '{claim_severity}' but evidence indicates '{evidence_severity}'"
                )

        # Check for negation mismatches
        claim_has_negation = any(neg in claim_lower.split() for neg in self.NEGATIONS)
        evidence_has_negation = any(neg in evidence_lower.split() for neg in self.NEGATIONS)

        # Look for critical statements with opposite negations
        critical_phrases = ["indicated", "approved", "recommended", "safe", "effective", "causes"]
        for phrase in critical_phrases:
            if phrase in claim_lower:
                # Check context around the phrase
                claim_context = self._get_context_around_phrase(claim_lower, phrase, window=3)
                evidence_context = self._get_context_around_phrase(evidence_lower, phrase, window=3)

                claim_neg_in_context = any(neg in claim_context.split() for neg in self.NEGATIONS)
                evidence_neg_in_context = any(neg in evidence_context.split() for neg in self.NEGATIONS)

                if claim_neg_in_context != evidence_neg_in_context:
                    issues.append(
                        f"Negation mismatch: Claim and evidence have opposite meanings for '{phrase}'"
                    )

        return issues

    def _get_context_around_phrase(self, text: str, phrase: str, window: int = 3) -> str:
        """Get words around a phrase (window words before and after)."""
        words = text.split()
        for i, word in enumerate(words):
            if phrase in word:
                start = max(0, i - window)
                end = min(len(words), i + window + 1)
                return " ".join(words[start:end])
        return ""

    def _detect_hallucinated_concepts(self, claim_lower: str, evidence_lower: str) -> List[str]:
        """
        Detect if claim mentions critical medical concepts not present in evidence.

        Issue #4: Hallucination detection - If claim says "kidney failure" but evidence doesn't, reject
        """
        issues = []

        for term in self.CRITICAL_TERMS:
            if term in claim_lower:
                # This critical term appears in claim - verify it's in evidence
                if term not in evidence_lower:
                    # Check for synonyms/related terms
                    synonyms = self._get_synonyms(term)
                    found_synonym = any(syn in evidence_lower for syn in synonyms)

                    if not found_synonym:
                        issues.append(
                            f"Critical hallucination: Claim mentions '{term}' but this is not supported by evidence"
                        )

        return issues

    def _get_synonyms(self, term: str) -> Set[str]:
        """Get medical synonyms for critical terms."""
        synonym_map = {
            "death": {"fatal", "lethal", "mortality", "died"},
            "fatal": {"death", "lethal", "mortality", "life-threatening"},
            "kidney failure": {"renal failure", "renal insufficiency"},
            "liver failure": {"hepatic failure", "hepatotoxicity"},
            "heart failure": {"cardiac failure", "congestive heart failure", "chf"},
            "heart attack": {"myocardial infarction", "mi", "cardiac arrest"},
            "stroke": {"cerebrovascular accident", "cva", "brain attack"},
            "cancer": {"carcinoma", "tumor", "malignancy", "neoplasm"},
        }
        return synonym_map.get(term, set())

    def _check_percentage_claims(self, claim: str, evidence: str) -> List[str]:
        """
        Check for suspicious percentage claims (often hallucinations).

        e.g., "increases risk by 300%" is usually fabricated
        """
        issues = []

        # Find percentage patterns in claim
        percentages = re.findall(self.SUSPICIOUS_PERCENTAGE_PATTERN, claim)

        if percentages:
            # Check if these percentages appear in evidence
            for pct in percentages:
                if pct not in evidence:
                    # Percentage claim not found in evidence
                    # Check if it's paired with critical risk terms
                    claim_lower = claim.lower()
                    risk_terms = ["increase", "risk", "death", "failure", "damage"]

                    if any(term in claim_lower for term in risk_terms):
                        issues.append(
                            f"Unsupported percentage claim: '{pct}' risk claim not found in evidence"
                        )

        return issues

    def _validate_relations(self, claim: str, evidence_texts: List[str]) -> List[str]:
        """
        Validate that relationships stated in claim are present in evidence.

        Issue #5: Relation verification - Verify the ACTUAL relationship, not just entity presence
        """
        issues = []
        claim_lower = claim.lower()

        # Key relationship patterns to check
        # Format: (pattern in claim, what to check in evidence)
        relationship_checks = [
            # "X is used for Y" - indication relationships
            (r"(\w+)\s+is\s+used\s+(?:to\s+)?(?:treat|for|relieve)", "indication relationship"),
            # "X causes Y" - adverse effect relationships
            (r"(\w+)\s+causes?\s+(\w+)", "causal relationship"),
            # "X is contraindicated in Y" - contraindication relationships
            (r"(\w+)\s+is\s+contraindicated", "contraindication relationship"),
            # "X may cause Y" - warning relationships
            (r"(\w+)\s+may\s+cause", "warning relationship"),
            # "X prevents/treats Y" - therapeutic relationships
            (r"(\w+)\s+(?:prevents?|treats?)", "therapeutic relationship"),
        ]

        for pattern, rel_type in relationship_checks:
            match = re.search(pattern, claim_lower)
            if match:
                # Found a relationship claim - verify it's supported
                # Extract the subjects/objects
                matched_text = match.group(0)

                # Check if this exact relationship appears in evidence
                relationship_found = any(
                    self._check_relationship_in_text(matched_text, evidence_text, rel_type)
                    for evidence_text in evidence_texts
                )

                if not relationship_found:
                    issues.append(
                        f"Unsupported relationship: Claim states '{matched_text}' ({rel_type}) "
                        f"but evidence does not clearly support this specific relationship"
                    )

        return issues

    def _check_relationship_in_text(self, claim_rel: str, evidence_text: str, rel_type: str) -> bool:
        """
        Check if a specific relationship from claim is present in evidence text.
        """
        evidence_lower = evidence_text.lower()

        # For "used for" / indication relationships
        if "used" in claim_rel or "indicated" in claim_rel or "relief" in claim_rel:
            # Check if evidence mentions indications/uses
            if any(keyword in evidence_lower for keyword in ["indicated", "used", "treat", "relief", "manage"]):
                # Extract key terms from claim and check if in evidence
                claim_terms = set(claim_rel.split()) - {"is", "used", "to", "for", "the", "a", "an"}
                evidence_terms = set(evidence_lower.split())
                # If most key terms present, relationship is supported
                overlap = claim_terms & evidence_terms
                return len(overlap) >= len(claim_terms) * 0.6

        # For "causes" relationships
        if "cause" in claim_rel:
            if any(keyword in evidence_lower for keyword in ["cause", "may occur", "can occur", "result in"]):
                claim_terms = set(claim_rel.split()) - {"causes", "may", "cause", "can"}
                evidence_terms = set(evidence_lower.split())
                overlap = claim_terms & evidence_terms
                return len(overlap) >= len(claim_terms) * 0.6

        # For contraindication relationships
        if "contraindicated" in claim_rel:
            if "contraindicated" in evidence_lower or "should not" in evidence_lower:
                return True

        return False


def get_hallucination_validator() -> HallucinationValidator:
    """Get singleton instance of hallucination validator."""
    return HallucinationValidator()
