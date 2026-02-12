"""
Rule-Based Claim Parser for TruthLayer
Converts natural language claims into structured Neo4j queries
NO LLM - Pure regex pattern matching for 100% reliability
"""
import re
from typing import Optional, Dict, Any, List, Tuple
from dataclasses import dataclass
from loguru import logger


@dataclass
class ParsedClaim:
    """Structured representation of a parsed claim"""
    drug_name: str
    claim_type: str  # dosage, indication, warning, contraindication
    properties: Dict[str, Any]
    query_template: str
    confidence: float = 1.0
    raw_claim: str = ""


class ClaimParser:
    """
    Rule-based parser for pharmaceutical claims.

    Supports:
    - Dosage claims: "Ibuprofen max daily dose 3200mg"
    - Indication claims: "Morphine for severe pain"
    - Warning claims: "Aspirin may cause stomach bleeding"
    - Contraindication claims: "Ibuprofen contraindicated in aspirin allergy"
    """

    # Common pharmaceutical drugs (expandable)
    KNOWN_DRUGS = {
        "ibuprofen", "acetaminophen", "aspirin", "morphine", "codeine",
        "hydrocodone", "oxycodone", "fentanyl", "metformin", "insulin",
        "lisinopril", "amlodipine", "atorvastatin", "simvastatin",
        "omeprazole", "pantoprazole", "levothyroxine", "albuterol",
        "gabapentin", "pregabalin", "amoxicillin", "azithromycin",
        "ciprofloxacin", "prednisone", "dexamethasone", "warfarin",
        "apixaban", "rivaroxaban", "sertraline", "fluoxetine",
        "escitalopram", "bupropion", "duloxetine", "montelukast"
    }

    # Dosage patterns
    DOSAGE_KEYWORDS = {
        "max": "HAS_MAX_DAILY_DOSE",
        "maximum": "HAS_MAX_DAILY_DOSE",
        "limit": "HAS_MAX_DAILY_DOSE",
        "single": "HAS_SINGLE_DOSE",
        "initial": "HAS_INITIAL_DOSE",
        "starting": "HAS_INITIAL_DOSE",
        "maintenance": "HAS_MAINTENANCE_DOSE",
        "recommended": "HAS_RECOMMENDED_DOSE"
    }

    # Frequency keywords
    FREQUENCY_MAP = {
        "daily": "daily",
        "per day": "daily",
        "every day": "daily",
        "every 4 hours": "every_4_hours",
        "every 6 hours": "every_6_hours",
        "every 8 hours": "every_8_hours",
        "every 12 hours": "every_12_hours",
        "twice daily": "twice_daily",
        "three times daily": "three_times_daily",
        "four times daily": "four_times_daily"
    }

    # Severity levels
    SEVERITY_LEVELS = ["mild", "moderate", "severe", "critical"]

    # Patient types
    PATIENT_TYPES = ["adult", "pediatric", "child", "infant", "geriatric", "elderly"]

    # Medical conditions (common indications)
    CONDITIONS = {
        "pain", "fever", "inflammation", "diabetes", "hypertension",
        "depression", "anxiety", "infection", "asthma", "copd",
        "arthritis", "migraine", "headache", "nausea", "vomiting",
        "diarrhea", "constipation", "insomnia", "seizures", "epilepsy"
    }

    def __init__(self):
        """Initialize claim parser"""
        # Compile regex patterns for better performance
        self._number_pattern = re.compile(r'(\d+(?:\.\d+)?)\s*([a-zA-Z]+)?')
        self._drug_pattern = re.compile(r'\b(' + '|'.join(self.KNOWN_DRUGS) + r')\b', re.IGNORECASE)

    def parse(self, claim: str) -> Optional[ParsedClaim]:
        """
        Parse a claim into structured format.

        Args:
            claim: Natural language claim string

        Returns:
            ParsedClaim object or None if parsing fails
        """
        claim_lower = claim.lower().strip()

        # Step 1: Extract drug name
        drug_name = self._extract_drug_name(claim_lower)
        if not drug_name:
            logger.warning(f"Could not extract drug name from: {claim}")
            return None

        # Step 2: Determine claim type
        claim_type = self._determine_claim_type(claim_lower)

        # Step 3: Parse based on type
        if claim_type == "dosage":
            return self._parse_dosage_claim(drug_name, claim_lower, claim)
        elif claim_type == "indication":
            return self._parse_indication_claim(drug_name, claim_lower, claim)
        elif claim_type == "warning":
            return self._parse_warning_claim(drug_name, claim_lower, claim)
        elif claim_type == "contraindication":
            return self._parse_contraindication_claim(drug_name, claim_lower, claim)
        else:
            logger.warning(f"Unknown claim type for: {claim}")
            return None

    def _extract_drug_name(self, claim_lower: str) -> Optional[str]:
        """Extract drug name from claim"""
        match = self._drug_pattern.search(claim_lower)
        if match:
            return match.group(1).lower()

        # Fallback: first capitalized word might be drug name
        words = claim_lower.split()
        for word in words:
            if word in self.KNOWN_DRUGS:
                return word

        return None

    def _determine_claim_type(self, claim_lower: str) -> str:
        """Determine the type of claim"""
        # Check contraindication first (more specific)
        if any(kw in claim_lower for kw in ["contraindicated", "avoid", "do not use", "should not"]):
            return "contraindication"

        # Warning indicators
        if any(kw in claim_lower for kw in ["may cause", "can cause", "risk of", "warning", "adverse"]):
            return "warning"

        # Dosage indicators
        if any(kw in claim_lower for kw in ["dose", "mg", "ml", "tablet", "capsule", "maximum", "limit"]):
            return "dosage"

        # Indication indicators (checked last as it's most generic)
        if any(kw in claim_lower for kw in ["for", "treats", "indicated", "used to", "management of"]):
            return "indication"

        return "unknown"

    def _parse_dosage_claim(self, drug_name: str, claim_lower: str, raw_claim: str) -> ParsedClaim:
        """Parse dosage-related claims"""
        # Extract numerical value and unit
        numbers = self._extract_numbers_with_units(claim_lower)

        if not numbers:
            return None

        value, unit = numbers[0]  # Take first number found

        # Determine relationship type (max, single, initial, etc.)
        relationship = "HAS_MAX_DAILY_DOSE"  # Default
        for keyword, rel in self.DOSAGE_KEYWORDS.items():
            if keyword in claim_lower:
                relationship = rel
                break

        # Extract frequency
        frequency = self._extract_frequency(claim_lower)

        # Extract patient type
        patient_type = self._extract_patient_type(claim_lower)

        properties = {
            "drug": drug_name,
            "value": value,
            "unit": unit,
            "frequency": frequency or "daily",
            "patient_type": patient_type or "adult"
        }

        # Determine query template based on relationship
        if "daily" in relationship.lower():
            query_template = "max_daily_dose"
        elif "single" in relationship.lower():
            query_template = "single_dose"
        else:
            query_template = "recommended_dose"

        return ParsedClaim(
            drug_name=drug_name,
            claim_type="dosage",
            properties=properties,
            query_template=query_template,
            raw_claim=raw_claim
        )

    def _parse_indication_claim(self, drug_name: str, claim_lower: str, raw_claim: str) -> ParsedClaim:
        """Parse indication-related claims"""
        # Extract condition
        condition = self._extract_condition(claim_lower)

        # Extract severity
        severity = self._extract_severity(claim_lower)

        # Extract patient group
        patient_group = self._extract_patient_type(claim_lower)

        properties = {
            "drug": drug_name,
            "condition": condition or "unknown",
            "severity": severity,
            "patient_group": patient_group
        }

        return ParsedClaim(
            drug_name=drug_name,
            claim_type="indication",
            properties=properties,
            query_template="indication",
            raw_claim=raw_claim
        )

    def _parse_warning_claim(self, drug_name: str, claim_lower: str, raw_claim: str) -> ParsedClaim:
        """Parse warning-related claims"""
        # Extract what it causes
        effect = self._extract_warning_effect(claim_lower)

        # Extract severity
        severity = self._extract_severity(claim_lower)

        properties = {
            "drug": drug_name,
            "effect": effect,
            "severity": severity or "moderate"
        }

        return ParsedClaim(
            drug_name=drug_name,
            claim_type="warning",
            properties=properties,
            query_template="warning",
            raw_claim=raw_claim
        )

    def _parse_contraindication_claim(self, drug_name: str, claim_lower: str, raw_claim: str) -> ParsedClaim:
        """Parse contraindication-related claims"""
        # Extract condition to avoid
        condition = self._extract_contraindication_condition(claim_lower)

        properties = {
            "drug": drug_name,
            "condition": condition or "unknown"
        }

        return ParsedClaim(
            drug_name=drug_name,
            claim_type="contraindication",
            properties=properties,
            query_template="contraindication",
            raw_claim=raw_claim
        )

    def _extract_numbers_with_units(self, text: str) -> List[Tuple[float, str]]:
        """Extract (number, unit) tuples from text"""
        results = []
        matches = self._number_pattern.findall(text)

        for num_str, unit in matches:
            try:
                value = float(num_str)
                # Normalize unit
                unit_lower = unit.lower() if unit else "mg"
                results.append((value, unit_lower))
            except ValueError:
                continue

        return results

    def _extract_frequency(self, text: str) -> Optional[str]:
        """Extract frequency from text"""
        for freq_phrase, freq_value in self.FREQUENCY_MAP.items():
            if freq_phrase in text:
                return freq_value
        return None

    def _extract_patient_type(self, text: str) -> Optional[str]:
        """Extract patient type from text"""
        for pt in self.PATIENT_TYPES:
            if pt in text:
                return pt
        return None

    def _extract_severity(self, text: str) -> Optional[str]:
        """Extract severity level from text"""
        for severity in self.SEVERITY_LEVELS:
            if severity in text:
                return severity
        return None

    def _extract_condition(self, text: str) -> Optional[str]:
        """Extract medical condition from text"""
        # Look for "for <condition>" pattern
        for_match = re.search(r'for\s+(\w+(?:\s+\w+)?)', text)
        if for_match:
            return for_match.group(1).strip()

        # Look for known conditions
        for condition in self.CONDITIONS:
            if condition in text:
                return condition

        return None

    def _extract_warning_effect(self, text: str) -> str:
        """Extract warning effect from text"""
        # Look for "may cause <effect>" pattern
        cause_match = re.search(r'(?:may|can)\s+cause\s+(.+?)(?:\.|$)', text)
        if cause_match:
            return cause_match.group(1).strip()

        # Look for "risk of <effect>" pattern
        risk_match = re.search(r'risk\s+of\s+(.+?)(?:\.|$)', text)
        if risk_match:
            return risk_match.group(1).strip()

        return "unknown"

    def _extract_contraindication_condition(self, text: str) -> str:
        """Extract contraindication condition from text"""
        # Look for "contraindicated in <condition>" pattern
        contra_match = re.search(r'contraindicated\s+(?:in|with)\s+(.+?)(?:\.|$)', text)
        if contra_match:
            return contra_match.group(1).strip()

        # Look for "avoid in <condition>" pattern
        avoid_match = re.search(r'avoid\s+(?:in|with)\s+(.+?)(?:\.|$)', text)
        if avoid_match:
            return avoid_match.group(1).strip()

        return "unknown"


# Global singleton instance
_claim_parser: Optional[ClaimParser] = None


def get_claim_parser() -> ClaimParser:
    """
    Get or create global claim parser instance.

    Returns:
        ClaimParser singleton instance
    """
    global _claim_parser

    if _claim_parser is None:
        _claim_parser = ClaimParser()

    return _claim_parser
