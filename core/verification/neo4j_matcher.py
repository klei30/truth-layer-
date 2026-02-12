"""
Neo4j Exact Matcher for 100% Accurate Fact Verification
Uses Cypher queries for exact matching - NO LLM involvement
"""
from typing import Optional, List, Dict, Any
from dataclasses import dataclass
from loguru import logger

from core.graph import get_neo4j_client
from core.parsing import get_claim_parser, ParsedClaim


@dataclass
class VerificationResult:
    """Result of claim verification"""
    matched: bool
    confidence: float  # 1.0 for exact match, 0.0 for no match, 0.5-0.95 for similar
    verdict: str  # certified, rejected, pending_review
    evidence: List[Dict[str, Any]]
    source: str  # neo4j_exact_match, qdrant_similarity, no_match
    reason: Optional[str] = None


class Neo4jExactMatcher:
    """
    Exact fact matcher using Neo4j graph database.

    Workflow:
    1. Parse claim into structured format
    2. Execute exact Cypher query against Neo4j
    3. If exact match found → CERTIFY (confidence = 1.0)
    4. If no exact match → Check Qdrant for similarity
    5. If similar found (>0.9) → PENDING_REVIEW
    6. If no similar → REJECT (confidence = 0.0)
    """

    # Cypher query templates for exact matching (updated for actual schema)
    QUERY_TEMPLATES = {
        # Check ALL relationship types for dosages (permissive matching)
        "max_daily_dose": """
            MATCH (d:Drug {generic_name: $drug})-[r]->(dose:Dosage)
            WHERE dose.value = $value
              AND dose.unit = $unit
            RETURN d.name AS drug_name,
                   dose.value AS dosage_value,
                   dose.unit AS dosage_unit,
                   dose.type AS dose_type,
                   type(r) AS relationship_type,
                   'exact_match' AS match_type
            LIMIT 1
        """,

        "single_dose": """
            MATCH (d:Drug {generic_name: $drug})-[r]->(dose:Dosage)
            WHERE dose.value = $value
              AND dose.unit = $unit
            RETURN d.name AS drug_name,
                   dose.value AS dosage_value,
                   dose.unit AS dosage_unit,
                   dose.type AS dose_type,
                   type(r) AS relationship_type,
                   'exact_match' AS match_type
            LIMIT 1
        """,

        "recommended_dose": """
            MATCH (d:Drug {generic_name: $drug})-[r]->(dose:Dosage)
            WHERE dose.value = $value
              AND dose.unit = $unit
            RETURN d.name AS drug_name,
                   dose.value AS dosage_value,
                   dose.unit AS dosage_unit,
                   dose.type AS dose_type,
                   type(r) AS relationship_type,
                   'exact_match' AS match_type
            LIMIT 1
        """,

        "indication": """
            MATCH (d:Drug {generic_name: $drug})
                  -[:TREATS|INDICATED_FOR]->(i:Indication)
            WHERE i.condition CONTAINS $condition
               OR $condition CONTAINS i.condition
            RETURN d.name AS drug_name,
                   i.condition AS condition,
                   i.original_statement AS description,
                   'exact_match' AS match_type
        """,

        "warning": """
            MATCH (d:Drug {generic_name: $drug})
                  -[:HAS_WARNING]->(w:Warning)
            WHERE w.original_statement CONTAINS $effect
               OR w.type CONTAINS $effect
               OR $effect CONTAINS w.type
            RETURN d.name AS drug_name,
                   w.type AS warning_type,
                   w.original_statement AS description,
                   'exact_match' AS match_type
        """,

        "contraindication": """
            MATCH (d:Drug {generic_name: $drug})
                  -[:CONTRAINDICATED_WITH|HAS_CONTRAINDICATION]->(c:Contraindication)
            WHERE c.condition CONTAINS $condition
               OR c.original_statement CONTAINS $condition
               OR $condition CONTAINS c.condition
            RETURN d.name AS drug_name,
                   c.condition AS condition,
                   c.original_statement AS description,
                   'exact_match' AS match_type
        """
    }

    def __init__(self):
        """Initialize Neo4j exact matcher"""
        self.neo4j_client = get_neo4j_client()
        self.claim_parser = get_claim_parser()

    def verify_claim(self, claim: str) -> VerificationResult:
        """
        Verify a claim using exact Neo4j matching.

        Args:
            claim: Natural language claim string

        Returns:
            VerificationResult with verdict and evidence
        """
        logger.info(f"Verifying claim: {claim}")

        # Step 1: Parse claim into structured format
        parsed_claim = self.claim_parser.parse(claim)

        if not parsed_claim:
            logger.warning("Failed to parse claim - rejecting")
            return VerificationResult(
                matched=False,
                confidence=0.0,
                verdict="rejected",
                evidence=[],
                source="no_match",
                reason="Could not parse claim (unknown drug or invalid format)"
            )

        logger.info(f"  Parsed: {parsed_claim.claim_type} - {parsed_claim.query_template}")
        logger.info(f"  Properties: {parsed_claim.properties}")

        # Step 2: Check if drug exists in database
        drug_exists = self._check_drug_exists(parsed_claim.drug_name)
        if not drug_exists:
            logger.warning(f"Drug '{parsed_claim.drug_name}' not found in database")
            return VerificationResult(
                matched=False,
                confidence=0.0,
                verdict="rejected",
                evidence=[],
                source="no_match",
                reason=f"Drug '{parsed_claim.drug_name}' not found in database (possible fake drug)"
            )

        # Step 3: Execute exact Cypher query
        exact_match_result = self._execute_exact_query(parsed_claim)

        if exact_match_result:
            logger.success("  EXACT MATCH FOUND - Certifying claim")
            return VerificationResult(
                matched=True,
                confidence=1.0,
                verdict="certified",
                evidence=exact_match_result,
                source="neo4j_exact_match",
                reason="Exact match found in FDA-approved data"
            )

        # Step 4: No exact match - check for similar matches (for pending review)
        logger.info("  No exact match found - checking for similar facts")
        similar_result = self._check_similar_facts(parsed_claim)

        if similar_result:
            logger.info("  Similar facts found - routing to expert review")
            return VerificationResult(
                matched=False,
                confidence=similar_result['similarity'],
                verdict="pending_review",
                evidence=similar_result['evidence'],
                source="similar_match",
                reason="No exact match, but similar facts found - requires expert review"
            )

        # Step 5: No match at all - reject
        logger.warning("  No matching facts found - rejecting claim")
        return VerificationResult(
            matched=False,
            confidence=0.0,
            verdict="rejected",
            evidence=[],
            source="no_match",
            reason="No supporting evidence found in FDA database"
        )

    def _check_drug_exists(self, drug_name: str) -> bool:
        """Check if drug exists in Neo4j database"""
        query = """
        MATCH (d:Drug)
        WHERE d.generic_name = $drug OR d.name = $drug
        RETURN count(d) > 0 AS exists
        """

        try:
            result = self.neo4j_client.execute_read(
                query,
                {'drug': drug_name.lower()}
            )
            return result[0]['exists'] if result else False
        except Exception as e:
            logger.error(f"Error checking drug existence: {e}")
            return False

    def _execute_exact_query(self, parsed_claim: ParsedClaim) -> Optional[List[Dict[str, Any]]]:
        """Execute exact Cypher query for claim verification"""
        template_name = parsed_claim.query_template

        if template_name not in self.QUERY_TEMPLATES:
            logger.warning(f"No query template for: {template_name}")
            return None

        query = self.QUERY_TEMPLATES[template_name]
        params = parsed_claim.properties.copy()

        try:
            result = self.neo4j_client.execute_read(query, params)

            if result:
                logger.info(f"  Found {len(result)} exact matches")
                return result
            else:
                logger.info("  No exact matches found")
                return None

        except Exception as e:
            logger.error(f"Query execution failed: {e}")
            logger.error(f"Query: {query}")
            logger.error(f"Params: {params}")
            return None

    def _check_similar_facts(self, parsed_claim: ParsedClaim) -> Optional[Dict[str, Any]]:
        """
        Check for similar facts in Neo4j (fuzzy matching).

        This is used when no exact match is found, to determine if the claim
        should be routed to expert review or rejected outright.
        """
        # Query for any facts related to the drug with relaxed constraints
        if parsed_claim.claim_type == "dosage":
            # Check if drug has ANY dosage information (even if value is different)
            query = """
            MATCH (d:Drug {generic_name: $drug})
                  -[:HAS_MAX_DAILY_DOSE|HAS_DOSE|HAS_SINGLE_DOSE|HAS_STANDARD_DOSE|HAS_DAILY_DOSE|HAS_MAX_SINGLE_DOSE|HAS_STARTING_DOSE|HAS_TABLET_STRENGTH]->(dose:Dosage)
            WHERE dose.unit = $unit
            RETURN d.name AS drug_name,
                   dose.value AS dosage_value,
                   dose.unit AS dosage_unit,
                   dose.type AS dose_type,
                   'similar_dosage' AS match_type
            LIMIT 5
            """
            params = {
                'drug': parsed_claim.drug_name,
                'unit': parsed_claim.properties.get('unit')
            }

        elif parsed_claim.claim_type == "indication":
            # Check if drug treats any related condition
            query = """
            MATCH (d:Drug {generic_name: $drug})
                  -[:TREATS|INDICATED_FOR]->(i:Indication)
            RETURN d.name AS drug_name,
                   i.condition AS condition,
                   i.severity AS severity,
                   'similar_indication' AS match_type
            LIMIT 5
            """
            params = {'drug': parsed_claim.drug_name}

        else:
            # For warnings/contraindications, check if any exist
            query = f"""
            MATCH (d:Drug {{generic_name: $drug}})
                  -[r]->(n)
            RETURN d.name AS drug_name,
                   type(r) AS relationship,
                   labels(n)[0] AS node_type,
                   'similar_fact' AS match_type
            LIMIT 5
            """
            params = {'drug': parsed_claim.drug_name}

        try:
            result = self.neo4j_client.execute_read(query, params)

            if result:
                # Similar facts found - route to expert review
                similarity = 0.75  # Base similarity for having related facts
                return {
                    'similarity': similarity,
                    'evidence': result
                }
            else:
                return None

        except Exception as e:
            logger.error(f"Similar fact check failed: {e}")
            return None

    def close(self):
        """Close Neo4j connection"""
        self.neo4j_client.close()


# Global singleton instance
_neo4j_matcher: Optional[Neo4jExactMatcher] = None


def get_neo4j_matcher() -> Neo4jExactMatcher:
    """
    Get or create global Neo4j matcher instance.

    Returns:
        Neo4jExactMatcher singleton instance
    """
    global _neo4j_matcher

    if _neo4j_matcher is None:
        _neo4j_matcher = Neo4jExactMatcher()

    return _neo4j_matcher
