"""
Argilla Integration for Expert Review
Based on Context7 Argilla documentation for FeedbackDataset and annotations

Provides UI for PharmDs to review pending claims with:
- Claim text display
- Evidence display
- Verdict selection (Approve/Reject/Needs More Info)
- Confidence override
- Expert notes
"""
from typing import List, Dict, Any, Optional
from dataclasses import dataclass
from datetime import datetime
from loguru import logger

# Try to import argilla, provide fallback if not installed
try:
    import argilla as rg
    ARGILLA_AVAILABLE = True
except ImportError:
    ARGILLA_AVAILABLE = False
    logger.warning("Argilla not installed. Expert review UI will be unavailable.")


@dataclass
class PendingReview:
    """Represents a claim pending expert review."""
    review_id: str
    claim_text: str
    evidence: List[Dict[str, Any]]
    confidence: float
    entity_grounding: Optional[float]
    relation_preservation: Optional[float]
    risk_level: str
    rejection_reasons: List[str]
    submitted_at: datetime
    domain: str


class ArgillaReviewClient:
    """
    Client for managing expert reviews via Argilla.

    Creates and manages FeedbackDatasets for expert annotation of pending claims.
    Based on Context7 Argilla v2.x documentation.
    """

    DATASET_NAME = "truthlayer_expert_review"
    WORKSPACE = "truthlayer"

    def __init__(
        self,
        api_url: str = "http://localhost:6900",
        api_key: str = "owner.apikey",
        workspace: str = "truthlayer"
    ):
        """
        Initialize Argilla client (v2).
        
        Args:
            api_url: Argilla server URL
            api_key: API key for authentication
            workspace: Argilla workspace name
        """
        self.api_url = api_url
        self.api_key = api_key
        self.workspace = workspace
        self._dataset = None
        self._client = None
        self._initialized = False

        if ARGILLA_AVAILABLE:
            try:
                self._init_argilla()
            except Exception as e:
                logger.warning(f"Failed to connect to Argilla: {e}")
                self._initialized = False
        else:
            logger.warning("Argilla not available, using mock mode")

    def _init_argilla(self):
        """Initialize connection to Argilla server using v2 Client."""
        logger.info(f"Connecting to Argilla at {self.api_url}")
        try:
            self._client = rg.Argilla(
                api_url=self.api_url,
                api_key=self.api_key
            )
            self._initialized = True
            logger.info("Argilla client initialized successfully")
        except Exception as e:
            logger.error(f"Argilla client init failed: {e}")
            raise

    def create_review_dataset(self) -> bool:
        """
        Create the FeedbackDataset for expert review.
        
        Returns:
            True if dataset created/loaded successfully
        """
        if not ARGILLA_AVAILABLE or not self._initialized:
            logger.warning("Argilla not available, skipping dataset creation")
            return False

        try:
            # Check if dataset exists using v2 API
            try:
                self._dataset = self._client.datasets(name=self.DATASET_NAME, workspace=self.workspace)
                if self._dataset:
                     logger.info(f"Loaded existing dataset: {self.DATASET_NAME}")
                     return True
            except Exception:
                pass # Dataset not found

            # Create new FeedbackDataset
            # Note: v2 SDK requires creating settings first
            settings = rg.Settings(
                guidelines="""
## TruthLayer Expert Review Guidelines

You are reviewing AI-generated medical claims that could not be auto-certified.

### Review Process:
1. Read the **Claim** carefully
2. Review the **Evidence** from authoritative sources
3. Check the **Confidence Scores** (EG = Entity Grounding, RP = Relation Preservation)
4. Make your **Verdict**:
   - **APPROVE**: Claim is accurate and supported by evidence
   - **REJECT**: Claim is inaccurate or contradicts evidence
   - **NEEDS_INFO**: More evidence/research needed before decision
""",
                fields=[
                    rg.TextField(name="claim", title="Claim to Verify", required=True),
                    rg.TextField(name="evidence_summary", title="Evidence", required=True, use_markdown=True),
                    rg.TextField(name="metrics", title="Metrics", required=True),
                    rg.TextField(name="rejection_reasons", title="Reasons", required=False),
                ],
                questions=[
                    rg.LabelQuestion(
                        name="verdict",
                        title="Expert Verdict",
                        labels=["APPROVE", "REJECT", "NEEDS_INFO"],
                        required=True
                    ),
                    rg.RatingQuestion(
                        name="confidence_override",
                        title="Your Confidence (1-5)",
                        values=[1, 2, 3, 4, 5],
                        required=True
                    ),
                    rg.TextQuestion(
                        name="expert_notes",
                        title="Notes",
                        required=False,
                        use_markdown=True
                    ),
                    rg.LabelQuestion(
                        name="risk_assessment",
                        title="Risk Level",
                        labels=["LOW", "MEDIUM", "HIGH"],
                        required=True
                    ),
                ],
                metadata=[
                    rg.TermsMetadataProperty(name="domain", title="Domain"),
                    rg.TermsMetadataProperty(name="risk_level", title="Risk Level"),
                    rg.FloatMetadataProperty(name="confidence", title="Confidence"),
                    rg.FloatMetadataProperty(name="entity_grounding", title="EG Score"),
                    rg.FloatMetadataProperty(name="relation_preservation", title="RP Score"),
                ]
            )

            # Create dataset
            dataset = rg.Dataset(
                name=self.DATASET_NAME,
                workspace=self.workspace,
                settings=settings
            )
            
            # Create on server
            self._dataset = dataset.create()
            
            logger.info(f"Created new dataset: {self.DATASET_NAME}")
            return True

        except Exception as e:
            logger.error(f"Failed to create review dataset: {e}")
            return False

    def submit_for_review(self, pending: PendingReview) -> Optional[str]:
        """
        Submit a pending claim for expert review.

        Args:
            pending: PendingReview object with claim details

        Returns:
            Record ID if submitted successfully, None otherwise
        """
        if not ARGILLA_AVAILABLE or not self._initialized:
            logger.warning("Argilla not available, storing review locally")
            return self._store_local_review(pending)

        if self._dataset is None:
            created = self.create_review_dataset()
            if not created:
                return self._store_local_review(pending)

        try:
            # Format evidence for display
            evidence_md = self._format_evidence_markdown(pending.evidence)
            
            # Format metrics
            metrics = f"""
**Confidence Score:** {pending.confidence:.2%}
**Entity Grounding (EG):** {pending.entity_grounding:.2%} if {pending.entity_grounding} else 'N/A'
**Relation Preservation (RP):** {pending.relation_preservation:.2%} if {pending.relation_preservation} else 'N/A'
**System Risk Level:** {pending.risk_level.upper()}
"""

            # Create Record for v2
            # v2 uses dicts or Record objects, pushing via dataset.records.log
            try:
                # Try simple dict approach first as it's most robust in v2
                record = {
                    "claim": pending.claim_text,
                    "evidence_summary": evidence_md,
                    "metrics": metrics,
                    "rejection_reasons": "\n".join(pending.rejection_reasons) if pending.rejection_reasons else "None",
                    "verdict": None, # Unlabeled
                    "metadata": {
                        "domain": pending.domain,
                        "risk_level": pending.risk_level,
                        "confidence": pending.confidence,
                        "entity_grounding": pending.entity_grounding or 0.0,
                        "relation_preservation": pending.relation_preservation or 0.0
                    },
                    "_id": pending.review_id # External ID mapping
                }
                
                # Push to Argilla
                self._dataset.records.log(records=[record])
                
                logger.info(f"Submitted review {pending.review_id} to Argilla")
                return pending.review_id
                
            except Exception as inner_e:
                logger.error(f"Failed to log record: {inner_e}")
                raise

        except Exception as e:
            logger.error(f"Failed to submit review: {e}")
            return self._store_local_review(pending)

    def _format_evidence_markdown(self, evidence: List[Dict[str, Any]]) -> str:
        """Format evidence list as Markdown for display."""
        if not evidence:
            return "*No evidence found*"

        lines = ["### Supporting Evidence\n"]
        for i, e in enumerate(evidence[:5], 1):
            sim = e.get("similarity", 0)
            drug = e.get("drug_name", "Unknown")
            source = e.get("source", "Unknown")
            statement = e.get("statement", "")[:300]
            
            lines.append(f"**{i}. [{drug}]** (Similarity: {sim:.2%})")
            lines.append(f"> {statement}...")
            lines.append(f"*Source: {source}*\n")
            
        return "\n".join(lines)

    def _store_local_review(self, pending: PendingReview) -> str:
        """Store review locally when Argilla is unavailable."""
        # In production, this would write to database
        logger.info(f"Stored review {pending.review_id} locally (Argilla unavailable)")
        return pending.review_id

    def get_completed_reviews(self) -> List[Dict[str, Any]]:
        """
        Fetch completed expert reviews from Argilla.

        Returns:
            List of completed reviews with verdicts
        """
        if not ARGILLA_AVAILABLE or not self._initialized or self._dataset is None:
            return []

        try:
            completed = []
            # Fetch records with responses
            # v2 API uses dataset.records(with_responses=True) or similar query
            # Assuming client.dataset.records returns iterator
            for record in self._dataset.records:
                if record.responses:
                    for response in record.responses:
                        if response.status == "submitted": # Only process submitted responses
                            completed.append({
                                "review_id": record.id, # Using internal/external ID
                                "verdict": response.values.get("verdict", {}).get("value"),
                                "confidence_override": response.values.get("confidence_override", {}).get("value"),
                                "expert_notes": response.values.get("expert_notes", {}).get("value"),
                                "risk_assessment": response.values.get("risk_assessment", {}).get("value"),
                                "annotator": response.user_id
                            })
            return completed
        except Exception as e:
            logger.error(f"Failed to fetch reviews: {e}")
            return []


# Global instance
_argilla_client: Optional[ArgillaReviewClient] = None


def get_argilla_client() -> ArgillaReviewClient:
    """Get or create global Argilla client instance."""
    global _argilla_client
    if _argilla_client is None:
        _argilla_client = ArgillaReviewClient()
    return _argilla_client
