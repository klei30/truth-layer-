"""
Semantic Retrieval using pgvector
Based on Context7 pgvector-python documentation

Enhanced with drug-specific filtering for better search quality.
"""
from typing import List, Dict, Any, Optional, Set
from sqlalchemy import select, func, text, literal, cast, or_
from sqlalchemy.ext.asyncio import AsyncSession
from pgvector.sqlalchemy import Vector
from sentence_transformers import SentenceTransformer
import numpy as np
import re
import time
from loguru import logger

from db.models import Fact
from config import settings
from core.cache import cached

# Prometheus metrics (optional)
try:
    from core.metrics import record_evidence_search, EVIDENCE_RETRIEVAL_LATENCY
    METRICS_AVAILABLE = True
except ImportError:
    METRICS_AVAILABLE = False


# Common drug names for extraction (lowercase)
KNOWN_DRUGS: Set[str] = {
    "ibuprofen", "acetaminophen", "aspirin", "naproxen", "paracetamol",
    "amoxicillin", "metformin", "lisinopril", "atorvastatin", "omeprazole",
    "amlodipine", "metoprolol", "losartan", "gabapentin", "hydrochlorothiazide",
    "sertraline", "simvastatin", "montelukast", "escitalopram", "pantoprazole",
    "oxycodone", "hydrocodone", "tramadol", "morphine", "fentanyl",
    "prednisone", "albuterol", "fluticasone", "cetirizine", "loratadine",
    "alprazolam", "glipizide", "celecoxib", "diphenhydramine", "fluoxetine",
    "advil", "tylenol", "motrin", "aleve", "excedrin"
}


class SemanticRetriever:
    """
    Semantic search over authoritative facts using pgvector.
    Implements hybrid search (vector + full-text) with drug-specific filtering.
    """

    def __init__(self):
        logger.info(f"Loading embedding model: {settings.embedding_model}")
        self.model = SentenceTransformer(settings.embedding_model)
        logger.info("Embedding model loaded successfully")

    def extract_drug_names(self, text: str) -> List[str]:
        """
        Extract drug names from text.

        Args:
            text: Input text to search for drug names

        Returns:
            List of found drug names (lowercase)
        """
        text_lower = text.lower()
        found_drugs = []

        for drug in KNOWN_DRUGS:
            if drug in text_lower:
                found_drugs.append(drug)

        return found_drugs

    def extract_dosage_value(self, text: str) -> Optional[float]:
        """
        Extract dosage value in mg from text.

        Args:
            text: Input text

        Returns:
            Dosage value in mg, or None if not found
        """
        # Pattern: "X mg" or "Xmg" or "X,000 mg"
        patterns = [
            r'(\d+(?:,\d+)?(?:\.\d+)?)\s*mg',
            r'(\d+(?:,\d+)?(?:\.\d+)?)\s*g',
        ]

        for pattern in patterns:
            match = re.search(pattern, text.lower())
            if match:
                value_str = match.group(1).replace(',', '')
                value = float(value_str)

                # Convert g to mg
                if 'g' in pattern and 'mg' not in pattern:
                    value *= 1000

                return value

        return None

    def deduplicate_evidence(self, evidence: List[Dict[str, Any]]) -> List[Dict[str, Any]]:
        """
        Deduplicate evidence items based on statement similarity.

        Removes duplicate FDA entries that have identical or very similar text,
        which commonly occurs with different formulations or manufacturers.

        Args:
            evidence: List of evidence items

        Returns:
            Deduplicated list of evidence items
        """
        if not evidence:
            return evidence

        seen_statements = set()
        unique_evidence = []

        for item in evidence:
            statement = item.get("statement", "")
            # Normalize statement for comparison (lowercase, remove extra whitespace)
            normalized = " ".join(statement.lower().split())

            # Create hash from first 150 chars for similarity matching
            stmt_hash = hash(normalized[:150])

            if stmt_hash not in seen_statements:
                seen_statements.add(stmt_hash)
                unique_evidence.append(item)

        removed = len(evidence) - len(unique_evidence)
        if removed > 0:
            logger.info(f"Deduplicated evidence: removed {removed} duplicate statements")

        return unique_evidence

    @cached(ttl=600, key_prefix="retrieval")  # Cache for 10 minutes
    async def retrieve(
        self,
        session: AsyncSession,
        query: str,
        k: int = 10,
        domain: Optional[str] = None,
        similarity_threshold: float = 0.0  # Lower threshold to allow more results
    ) -> List[Dict[str, Any]]:
        """
        Retrieve relevant facts using hybrid search with drug-specific filtering.

        Based on Context7 pgvector documentation for combining filters with vector search.

        Args:
            session: Database session
            query: Query text to search for
            k: Number of results to return
            domain: Optional domain filter (e.g., "pharma")
            similarity_threshold: Minimum similarity score (cosine distance < threshold)

        Returns:
            List of evidence items with fact details and similarity scores
        """
        start_time = time.perf_counter()
        cache_hit = False  # Will be True if decorator returns cached result

        logger.info(f"Retrieving facts for query: {query[:100]}...")

        # Extract drug names from query for targeted search
        drug_names = self.extract_drug_names(query)
        logger.info(f"Extracted drug names: {drug_names}")

        # Generate embedding for query
        # Note: Convert to string for asyncpg compatibility (unregistered vector type)
        embedding_list = [float(x) for x in self.model.encode(query)]
        query_embedding_str = f"[{','.join(str(f) for f in embedding_list)}]"

        # Extract dosage value from query for boosting
        query_dosage = self.extract_dosage_value(query)
        logger.info(f"Extracted dosage from query: {query_dosage}mg" if query_dosage else "No dosage in query")

        # Strategy: First search drug-specific facts, then fill with general results
        results = []

        if drug_names:
            # Search for drug-specific facts first
            drug_results = await self._drug_specific_search(
                session, query_embedding_str, drug_names, k, similarity_threshold, domain
            )
            results.extend(drug_results)
            logger.info(f"Found {len(drug_results)} drug-specific facts")

        # If not enough results, do general vector search
        if len(results) < k:
            remaining = k - len(results)
            general_results = await self._hybrid_search(
                session, query, query_embedding_str, remaining, domain, similarity_threshold,
                exclude_drugs=drug_names if drug_names else None
            )
            results.extend(general_results)

        # Deduplicate results to remove redundant FDA entries
        results = self.deduplicate_evidence(results)

        # Boost results with matching dosage values
        if query_dosage:
            results = self._boost_dosage_matches(results, query_dosage)
            logger.info("Applied dosage value boosting to results")

        # Boost results with exact drug name matches
        if drug_names:
            results = self._boost_drug_name_matches(results, drug_names)
            logger.info(f"Applied drug name boosting for: {drug_names}")

        # Record metrics
        if METRICS_AVAILABLE:
            duration = time.perf_counter() - start_time
            record_evidence_search(
                domain=domain or "pharma",
                cache_hit=cache_hit,
                duration=duration
            )

        logger.info(f"Retrieved {len(results)} total facts (after deduplication)")
        return results

    async def _drug_specific_search(
        self,
        session: AsyncSession,
        query_embedding: str,
        drug_names: List[str],
        k: int = 10,
        similarity_threshold: float = 0.0,
        domain: Optional[str] = None
    ) -> List[Dict[str, Any]]:
        """
        Search for facts specific to given drug names.

        Based on Context7 pgvector documentation for filtering with vector search.
        """
        vector_cast = func.cast(literal(query_embedding), Vector(settings.embedding_dimension))

        # Build filter for drug names (case-insensitive ILIKE)
        drug_filters = []
        for drug in drug_names:
            drug_filters.append(Fact.drug_name.ilike(f"%{drug}%"))

        # Build query with drug filter
        stmt = select(
            Fact,
            (1 - Fact.embedding.cosine_distance(vector_cast)).label('similarity')
        ).filter(
            or_(*drug_filters)  # Match any of the drug names
        ).filter(
            (1 - Fact.embedding.cosine_distance(vector_cast)) > similarity_threshold
        )

        # Add domain filter if specified
        if domain:
            stmt = stmt.filter(Fact.domain == domain)

        stmt = stmt.order_by(
            Fact.embedding.cosine_distance(vector_cast)
        ).limit(k)

        result = await session.execute(stmt)
        rows = result.all()

        facts = []
        for fact, similarity in rows:
            facts.append({
                "fact_id": fact.fact_id,
                "statement": fact.statement,
                "source": fact.source,
                "source_version": fact.source_version,
                "drug_name": fact.drug_name,
                "category": fact.category,
                "similarity": float(similarity),
                "rrf_score": float(similarity),
                "drug_matched": True,  # Flag indicating drug-specific match
                "max_daily_mg": fact.max_daily_mg  # Include for dosage boosting
            })

        return facts

    def _boost_dosage_matches(self, results: List[Dict[str, Any]], query_dosage: float) -> List[Dict[str, Any]]:
        """
        Boost ranking of facts with matching dosage values.

        Args:
            results: List of retrieval results
            query_dosage: Dosage value from query (in mg)

        Returns:
            Re-ranked results with boosted dosage matches
        """
        for result in results:
            fact_dosage = result.get("max_daily_mg")

            if fact_dosage:
                # Calculate dosage match score
                diff_pct = abs(fact_dosage - query_dosage) / query_dosage

                if diff_pct < 0.01:  # Within 1%
                    boost = 0.3
                elif diff_pct < 0.05:  # Within 5%
                    boost = 0.2
                elif diff_pct < 0.10:  # Within 10%
                    boost = 0.1
                else:
                    boost = 0.0

                # Apply boost to similarity score
                original_sim = result["similarity"]
                boosted_sim = min(1.0, original_sim + boost)
                result["similarity"] = boosted_sim
                result["dosage_boost"] = boost

                if boost > 0:
                    logger.debug(f"Boosted fact {result['fact_id']}: {original_sim:.3f} -> {boosted_sim:.3f} (dosage match: {fact_dosage}mg)")

        # Re-sort by boosted similarity
        results.sort(key=lambda x: x["similarity"], reverse=True)

        return results

    def _boost_drug_name_matches(self, results: List[Dict[str, Any]], query_drug_names: List[str]) -> List[Dict[str, Any]]:
        """
        Boost ranking of facts that match the drug names in the query.

        Args:
            results: List of retrieval results
            query_drug_names: List of drug names extracted from query

        Returns:
            Re-ranked results with drug name boosting applied
        """
        for result in results:
            fact_drug_name = result.get("drug_name", "").lower()

            # Check if fact's drug name matches any query drug names
            for query_drug in query_drug_names:
                if query_drug.lower() in fact_drug_name or fact_drug_name in query_drug.lower():
                    # Apply significant boost for exact drug match
                    boost = 0.15
                    original_sim = result["similarity"]
                    boosted_sim = min(1.0, original_sim + boost)
                    result["similarity"] = boosted_sim
                    result["drug_name_boost"] = boost

                    logger.debug(f"Boosted fact {result['fact_id']}: {original_sim:.3f} -> {boosted_sim:.3f} (drug name match: {fact_drug_name})")
                    break  # Only apply boost once per fact

        # Re-sort by boosted similarity
        results.sort(key=lambda x: x["similarity"], reverse=True)

        return results

    async def _vector_search(
        self,
        session: AsyncSession,
        query_embedding: np.ndarray,
        k: int = 20,
        domain: Optional[str] = None
    ) -> List[Dict[str, Any]]:
        """
        Pure vector similarity search using cosine distance.
        """
        # Build query
        stmt = select(
            Fact,
            (1 - Fact.embedding.cosine_distance(query_embedding)).label('similarity')
        ).order_by(Fact.embedding.cosine_distance(query_embedding))

        # Add domain filter if specified
        if domain:
            stmt = stmt.filter(Fact.domain == domain)

        stmt = stmt.limit(k)

        # Execute query
        result = await session.execute(stmt)
        rows = result.all()

        # Format results
        facts = []
        for fact, similarity in rows:
            facts.append({
                "fact_id": fact.fact_id,
                "statement": fact.statement,
                "source": fact.source,
                "source_version": fact.source_version,
                "drug_name": fact.drug_name,
                "category": fact.category,
                "similarity": float(similarity),
                "rank": len(facts) + 1
            })

        return facts

    async def _hybrid_search(
        self,
        session: AsyncSession,
        query: str,
        query_embedding: str,  # Changed to str
        k: int = 10,
        domain: Optional[str] = None,
        similarity_threshold: float = 0.0,  # Lower threshold
        exclude_drugs: Optional[List[str]] = None  # Exclude already-matched drugs
    ) -> List[Dict[str, Any]]:
        """
        Vector search using SQLAlchemy ORM with optional drug exclusion.

        Based on Context7 pgvector documentation for filtering with vector search.
        """
        vector_cast = func.cast(literal(query_embedding), Vector(settings.embedding_dimension))

        # Build SQLAlchemy query for vector search
        stmt = select(
            Fact,
            (1 - Fact.embedding.cosine_distance(vector_cast)).label('similarity')
        )

        # Exclude drugs that were already matched in drug-specific search
        if exclude_drugs:
            for drug in exclude_drugs:
                stmt = stmt.filter(~Fact.drug_name.ilike(f"%{drug}%"))

        # Add domain filter if specified
        if domain:
            stmt = stmt.filter(Fact.domain == domain)

        # Filter by similarity threshold
        stmt = stmt.filter(
            (1 - Fact.embedding.cosine_distance(vector_cast)) > similarity_threshold
        )

        # Order by similarity (best matches first)
        stmt = stmt.order_by(Fact.embedding.cosine_distance(vector_cast))

        # Limit results
        stmt = stmt.limit(k)

        # Execute query
        result = await session.execute(stmt)
        rows = result.all()

        # Format results
        facts = []
        for fact, similarity in rows:
            facts.append({
                "fact_id": fact.fact_id,
                "statement": fact.statement,
                "source": fact.source,
                "source_version": fact.source_version,
                "drug_name": fact.drug_name,
                "category": fact.category,
                "similarity": float(similarity),
                "rrf_score": float(similarity),
                "drug_matched": False,  # General search, not drug-specific
                "max_daily_mg": fact.max_daily_mg  # Include for dosage boosting
            })

        return facts


# Global retriever instance
_retriever = None


def get_retriever() -> SemanticRetriever:
    """Get or create global retriever instance"""
    global _retriever
    if _retriever is None:
        _retriever = SemanticRetriever()
    return _retriever
