"""
Initialize Argilla Dataset for TruthLayer Expert Review
Based on Context7 Argilla v2.x documentation

Creates the expert review dataset with:
- Claim text field
- Evidence display
- Verdict questions (Approve/Reject/Needs Info)
- Confidence override
- Expert notes
"""
import sys
import os

# Add project root to path
sys.path.insert(0, os.path.dirname(os.path.dirname(os.path.abspath(__file__))))

from loguru import logger


def check_argilla_connection():
    """Check if Argilla server is reachable."""
    import requests
    try:
        resp = requests.get("http://localhost:6900/api/_status", timeout=5)
        if resp.status_code == 200:
            logger.info("Argilla server is reachable")
            return True
        else:
            logger.warning(f"Argilla returned status {resp.status_code}")
            return False
    except Exception as e:
        logger.error(f"Cannot reach Argilla server: {e}")
        return False


def init_argilla_dataset():
    """Initialize the Argilla dataset for expert review using v2.x API."""
    try:
        import argilla as rg
        logger.info(f"Argilla SDK v{rg.__version__} imported successfully")
    except ImportError:
        logger.error("Argilla not installed. Run: pip install argilla")
        return False

    # Check server connection
    if not check_argilla_connection():
        logger.error("Argilla server not running. Start with: docker compose up -d argilla")
        return False

    # Connection settings from docker-compose.yml (Argilla v2.x)
    API_URL = "http://localhost:6900"
    API_KEY = "owner.apikey"  # API_KEY from docker-compose
    DATASET_NAME = "truthlayer_expert_review"

    try:
        # Connect using Argilla v2.x client
        logger.info("Connecting to Argilla v2.x...")
        client = rg.Argilla(api_url=API_URL, api_key=API_KEY)
        logger.info(f"Connected to Argilla. User: {client.me.username}")

        # Create workspace if it doesn't exist
        WORKSPACE_NAME = "truthlayer"
        workspace = None
        for ws in client.workspaces:
            if ws.name == WORKSPACE_NAME:
                workspace = ws
                logger.info(f"Found existing workspace: {WORKSPACE_NAME}")
                break

        if workspace is None:
            logger.info(f"Creating workspace: {WORKSPACE_NAME}")
            workspace = rg.Workspace(name=WORKSPACE_NAME, client=client)
            workspace.create()
            logger.info(f"Workspace '{WORKSPACE_NAME}' created")

        # Check if dataset already exists
        try:
            existing = client.datasets(name=DATASET_NAME, workspace=WORKSPACE_NAME)
            if existing:
                logger.info(f"Dataset '{DATASET_NAME}' already exists")
                print(f"\nDataset '{DATASET_NAME}' already exists!")
                print(f"URL: {API_URL}/dataset/{existing.id}/annotation-mode")
                return True
        except Exception:
            pass

        # Create dataset settings for expert review
        logger.info("Creating dataset settings...")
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

### Key Considerations:
- Verify drug names and dosages match exactly
- Check for logical consistency (e.g., "treats" vs "causes")
- Consider patient safety implications
- When in doubt, mark as NEEDS_INFO
            """,
            fields=[
                rg.TextField(
                    name="claim",
                    title="Claim to Verify",
                    required=True
                ),
                rg.TextField(
                    name="evidence_summary",
                    title="Evidence from Authoritative Sources",
                    required=True,
                    use_markdown=True
                ),
                rg.TextField(
                    name="metrics",
                    title="Verification Metrics",
                    required=True
                ),
                rg.TextField(
                    name="rejection_reasons",
                    title="System Rejection Reasons",
                    required=False
                ),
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
                    title="Your Confidence in Verdict (1-5)",
                    description="How confident are you in your decision?",
                    values=[1, 2, 3, 4, 5],
                    required=True
                ),
                rg.TextQuestion(
                    name="expert_notes",
                    title="Expert Notes",
                    description="Additional notes, corrections, or reasoning",
                    required=False,
                    use_markdown=True
                ),
                rg.LabelQuestion(
                    name="risk_assessment",
                    title="Risk Level Assessment",
                    labels=["LOW", "MEDIUM", "HIGH"],
                    required=True
                ),
            ],
            metadata=[
                rg.TermsMetadataProperty(
                    name="domain",
                    title="Domain",
                    options=["pharma", "legal", "financial"]
                ),
                rg.TermsMetadataProperty(
                    name="risk_level",
                    title="System Risk Level",
                    options=["low", "medium", "high"]
                ),
                rg.FloatMetadataProperty(
                    name="confidence",
                    title="System Confidence",
                    min=0.0,
                    max=1.0
                ),
                rg.FloatMetadataProperty(
                    name="entity_grounding",
                    title="Entity Grounding Score",
                    min=0.0,
                    max=1.0
                ),
                rg.FloatMetadataProperty(
                    name="relation_preservation",
                    title="Relation Preservation Score",
                    min=0.0,
                    max=1.0
                ),
            ]
        )

        # Create the dataset
        logger.info("Creating dataset on Argilla server...")
        dataset = rg.Dataset(
            name=DATASET_NAME,
            workspace=WORKSPACE_NAME,
            settings=settings,
            client=client
        )
        dataset.create()
        logger.info(f"Dataset '{DATASET_NAME}' created successfully!")

        # Add a sample record for testing
        logger.info("Adding sample record for testing...")
        sample_record = rg.Record(
            fields={
                "claim": "Ibuprofen can be used to treat fever and mild pain.",
                "evidence_summary": """### Supporting Evidence

**1. [IBUPROFEN]** (Similarity: 92.5%)
> Ibuprofen is a nonsteroidal anti-inflammatory drug (NSAID) used to treat fever, pain, and inflammation...
*Source: FDA DailyMed*

**2. [IBUPROFEN]** (Similarity: 88.3%)
> Maximum recommended daily dose is 3200mg for adults...
*Source: FDA DailyMed*
""",
                "metrics": """
**Confidence Score:** 78.50%
**Entity Grounding (EG):** 100.00%
**Relation Preservation (RP):** 85.00%
**System Risk Level:** MEDIUM
                """,
                "rejection_reasons": "Confidence below auto-certification threshold (0.85)"
            },
            metadata={
                "domain": "pharma",
                "risk_level": "medium",
                "confidence": 0.785,
                "entity_grounding": 1.0,
                "relation_preservation": 0.85
            },
            id="SAMPLE-001"
        )
        dataset.records.log([sample_record])
        logger.info("Sample record added")

        print("\n" + "=" * 60)
        print("ARGILLA DATASET INITIALIZED SUCCESSFULLY")
        print("=" * 60)
        print(f"Dataset: {DATASET_NAME}")
        print(f"URL: {API_URL}")
        print("\nLogin credentials:")
        print("  Username: owner")
        print("  Password: 12345678")
        print("=" * 60)

        return True

    except Exception as e:
        logger.error(f"Failed to initialize Argilla dataset: {e}")
        import traceback
        traceback.print_exc()
        return False


def main():
    print("=" * 60)
    print("TRUTHLAYER ARGILLA INITIALIZATION (v2.x)")
    print("=" * 60)

    success = init_argilla_dataset()

    if success:
        print("\n[SUCCESS] Argilla dataset ready for expert reviews")
    else:
        print("\n[FAILED] Could not initialize Argilla dataset")
        print("\nTroubleshooting:")
        print("1. Ensure Argilla is running: docker compose up -d argilla")
        print("2. Check Argilla logs: docker compose logs argilla")
        print("3. Visit http://localhost:6900 to verify access")
        sys.exit(1)


if __name__ == "__main__":
    main()
