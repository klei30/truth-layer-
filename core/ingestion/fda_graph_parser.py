"""
Rule-Based FDA Label Parser for Neo4j Knowledge Graph
Extracts structured pharmaceutical facts from FDA drug labels
NO LLM - Pure regex pattern matching for 100% reliability
"""
import re
from typing import List, Dict, Any, Optional, Tuple
from dataclasses import dataclass
from loguru import logger


@dataclass
class ParsedFact:
    """Structured fact extracted from FDA label"""
    fact_type: str  # dosage, indication, warning, contraindication
    drug_name: str
    properties: Dict[str, Any]
    source: str = "FDA"


class FDAGraphParser:
    """
    Rule-based parser for FDA drug labels.

    Extracts:
    - Dosages: Maximum daily dose, single dose, recommended dose
    - Indications: What the drug treats and severity
    - Warnings: Adverse effects and severity
    - Contraindications: When not to use the drug
    """

    def __init__(self):
        """Initialize FDA parser with regex patterns"""
        # Dosage patterns
        self.dosage_patterns = [
            # "maximum daily dose of 3200 mg"
            re.compile(r'maximum\s+daily\s+dose\s+(?:of\s+)?(\d+)\s*([a-zA-Z]+)', re.IGNORECASE),
            # "do not exceed 4000 mg in 24 hours"
            re.compile(r'do\s+not\s+exceed\s+(\d+)\s*([a-zA-Z]+)\s+(?:in\s+24\s+hours|per\s+day|daily)', re.IGNORECASE),
            # "maximum dose: 3200mg/day"
            re.compile(r'maximum\s+dose:?\s*(\d+)\s*([a-zA-Z]+)/day', re.IGNORECASE),
            # "not to exceed 1200 mg"
            re.compile(r'not\s+to\s+exceed\s+(\d+)\s*([a-zA-Z]+)', re.IGNORECASE),
            # "recommended dose is 400 mg"
            re.compile(r'recommended\s+dose\s+(?:is\s+)?(\d+)\s*([a-zA-Z]+)', re.IGNORECASE),
            # "usual dose: 200-400 mg"
            re.compile(r'usual\s+dose:?\s*(\d+)(?:-\d+)?\s*([a-zA-Z]+)', re.IGNORECASE),
        ]

        # Indication patterns
        self.indication_patterns = [
            # "indicated for the treatment of moderate pain"
            re.compile(r'indicated\s+for\s+(?:the\s+)?(?:treatment\s+of\s+|management\s+of\s+)?([^.;]+)', re.IGNORECASE),
            # "is indicated for pain"
            re.compile(r'is\s+indicated\s+for\s+([^.;]+)', re.IGNORECASE),
            # "for the relief of mild to moderate pain"
            re.compile(r'for\s+the\s+(?:relief|treatment|management)\s+of\s+([^.;]+)', re.IGNORECASE),
            # "used to treat diabetes"
            re.compile(r'used\s+to\s+treat\s+([^.;]+)', re.IGNORECASE),
        ]

        # Warning patterns
        self.warning_patterns = [
            # "may cause liver damage"
            re.compile(r'may\s+cause\s+([^.;]+)', re.IGNORECASE),
            # "can cause stomach bleeding"
            re.compile(r'can\s+cause\s+([^.;]+)', re.IGNORECASE),
            # "risk of liver failure"
            re.compile(r'risk\s+of\s+([^.;]+)', re.IGNORECASE),
            # "WARNING: Severe liver damage"
            re.compile(r'warning:?\s+([^.;]+)', re.IGNORECASE),
            # "adverse reactions include nausea"
            re.compile(r'adverse\s+reactions?\s+include\s+([^.;]+)', re.IGNORECASE),
        ]

        # Contraindication patterns
        self.contraindication_patterns = [
            # "contraindicated in patients with aspirin allergy"
            re.compile(r'contraindicated\s+(?:in\s+)?(?:patients\s+with\s+)?([^.;]+)', re.IGNORECASE),
            # "do not use in children"
            re.compile(r'do\s+not\s+use\s+(?:in\s+)?([^.;]+)', re.IGNORECASE),
            # "should not be used in pregnancy"
            re.compile(r'should\s+not\s+be\s+used\s+(?:in\s+)?([^.;]+)', re.IGNORECASE),
        ]

        # Severity keywords
        self.severity_map = {
            'mild': 'mild',
            'moderate': 'moderate',
            'moderately': 'moderate',
            'severe': 'severe',
            'seriously': 'severe',
            'critical': 'critical',
            'life-threatening': 'critical',
            'fatal': 'critical'
        }

    def parse_fda_label(self, drug_name: str, label_text: str) -> List[ParsedFact]:
        """
        Parse FDA drug label and extract all facts.

        Args:
            drug_name: Name of the drug
            label_text: Full FDA label text

        Returns:
            List of ParsedFact objects
        """
        facts = []

        # Normalize drug name
        drug_name_clean = drug_name.strip().upper()

        # Parse dosages
        dosage_facts = self._parse_dosages(drug_name_clean, label_text)
        facts.extend(dosage_facts)

        # Parse indications
        indication_facts = self._parse_indications(drug_name_clean, label_text)
        facts.extend(indication_facts)

        # Parse warnings
        warning_facts = self._parse_warnings(drug_name_clean, label_text)
        facts.extend(warning_facts)

        # Parse contraindications
        contraindication_facts = self._parse_contraindications(drug_name_clean, label_text)
        facts.extend(contraindication_facts)

        logger.info(f"Parsed {len(facts)} facts from {drug_name} label")
        return facts

    def _parse_dosages(self, drug_name: str, text: str) -> List[ParsedFact]:
        """Extract dosage information"""
        facts = []

        for pattern in self.dosage_patterns:
            matches = pattern.finditer(text)
            for match in matches:
                value = int(match.group(1))
                unit = match.group(2).lower()

                # Determine dosage type from context
                context = text[max(0, match.start()-50):match.end()+50].lower()

                if 'maximum' in context or 'exceed' in context or 'limit' in context:
                    dosage_type = 'maximum'
                    relationship = 'HAS_MAX_DAILY_DOSE'
                elif 'recommended' in context or 'usual' in context:
                    dosage_type = 'recommended'
                    relationship = 'HAS_RECOMMENDED_DOSE'
                else:
                    dosage_type = 'general'
                    relationship = 'HAS_DOSE'

                # Extract patient type if mentioned
                patient_type = 'adult'  # Default
                if 'pediatric' in context or 'child' in context:
                    patient_type = 'pediatric'
                elif 'geriatric' in context or 'elderly' in context:
                    patient_type = 'geriatric'

                properties = {
                    'value': value,
                    'unit': unit,
                    'frequency': 'daily',
                    'patient_type': patient_type,
                    'dosage_type': dosage_type,
                    'relationship': relationship
                }

                facts.append(ParsedFact(
                    fact_type='dosage',
                    drug_name=drug_name,
                    properties=properties
                ))

        return facts

    def _parse_indications(self, drug_name: str, text: str) -> List[ParsedFact]:
        """Extract indication information"""
        facts = []

        for pattern in self.indication_patterns:
            matches = pattern.finditer(text)
            for match in matches:
                indication_text = match.group(1).strip()

                # Clean up indication text
                indication_text = indication_text.rstrip('.,;')

                # Skip if too short or too long
                if len(indication_text) < 3 or len(indication_text) > 200:
                    continue

                # Extract severity if present
                severity = self._extract_severity(indication_text)

                # Extract condition (simplified)
                condition = self._simplify_condition(indication_text)

                properties = {
                    'condition': condition,
                    'severity': severity,
                    'description': indication_text,
                    'relationship': 'TREATS' if severity else 'INDICATED_FOR'
                }

                facts.append(ParsedFact(
                    fact_type='indication',
                    drug_name=drug_name,
                    properties=properties
                ))

        return facts

    def _parse_warnings(self, drug_name: str, text: str) -> List[ParsedFact]:
        """Extract warning information"""
        facts = []

        for pattern in self.warning_patterns:
            matches = pattern.finditer(text)
            for match in matches:
                warning_text = match.group(1).strip()

                # Clean up warning text
                warning_text = warning_text.rstrip('.,;')

                # Skip if too short or too long
                if len(warning_text) < 3 or len(warning_text) > 200:
                    continue

                # Extract severity
                severity = self._extract_severity(warning_text)
                if not severity:
                    severity = 'moderate'  # Default

                # Determine warning type
                warning_type = self._classify_warning_type(warning_text)

                properties = {
                    'type': warning_type,
                    'severity': severity,
                    'description': warning_text,
                    'relationship': 'HAS_WARNING'
                }

                facts.append(ParsedFact(
                    fact_type='warning',
                    drug_name=drug_name,
                    properties=properties
                ))

        return facts

    def _parse_contraindications(self, drug_name: str, text: str) -> List[ParsedFact]:
        """Extract contraindication information"""
        facts = []

        for pattern in self.contraindication_patterns:
            matches = pattern.finditer(text)
            for match in matches:
                contra_text = match.group(1).strip()

                # Clean up text
                contra_text = contra_text.rstrip('.,;')

                # Skip if too short or too long
                if len(contra_text) < 3 or len(contra_text) > 200:
                    continue

                # Extract condition
                condition = self._simplify_condition(contra_text)

                properties = {
                    'condition': condition,
                    'reason': contra_text,
                    'severity': 'high',  # Contraindications are always serious
                    'relationship': 'CONTRAINDICATED_WITH'
                }

                facts.append(ParsedFact(
                    fact_type='contraindication',
                    drug_name=drug_name,
                    properties=properties
                ))

        return facts

    def _extract_severity(self, text: str) -> Optional[str]:
        """Extract severity level from text"""
        text_lower = text.lower()
        for keyword, severity in self.severity_map.items():
            if keyword in text_lower:
                return severity
        return None

    def _simplify_condition(self, text: str) -> str:
        """Simplify medical condition text to key terms"""
        text_lower = text.lower()

        # Remove common filler words
        filler_words = ['the', 'a', 'an', 'of', 'in', 'with', 'to', 'for', 'and']
        words = text_lower.split()
        simplified = ' '.join(w for w in words if w not in filler_words)

        # Limit length
        if len(simplified) > 50:
            simplified = simplified[:50]

        return simplified.strip()

    def _classify_warning_type(self, text: str) -> str:
        """Classify warning type based on content"""
        text_lower = text.lower()

        if any(term in text_lower for term in ['liver', 'hepatic', 'hepatotoxicity']):
            return 'liver_warning'
        elif any(term in text_lower for term in ['kidney', 'renal']):
            return 'kidney_warning'
        elif any(term in text_lower for term in ['bleeding', 'hemorrhage']):
            return 'bleeding_warning'
        elif any(term in text_lower for term in ['allergy', 'allergic', 'hypersensitivity']):
            return 'allergy_warning'
        elif any(term in text_lower for term in ['cardiovascular', 'heart', 'cardiac']):
            return 'cardiovascular_warning'
        else:
            return 'adverse_reaction'


# Global singleton instance
_fda_parser: Optional[FDAGraphParser] = None


def get_fda_parser() -> FDAGraphParser:
    """
    Get or create global FDA parser instance.

    Returns:
        FDAGraphParser singleton instance
    """
    global _fda_parser

    if _fda_parser is None:
        _fda_parser = FDAGraphParser()

    return _fda_parser
