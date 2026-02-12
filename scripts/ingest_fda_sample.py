"""
Sample FDA Data Ingestion Script
Ingests drug label data from openFDA API into the database
"""
import sys
from pathlib import Path

# Add parent directory to Python path
sys.path.insert(0, str(Path(__file__).parent.parent))

import asyncio
import httpx
from sqlalchemy.ext.asyncio import AsyncSession
from sentence_transformers import SentenceTransformer
from loguru import logger
import argparse
from datetime import datetime

from db.session import AsyncSessionLocal
from db.models import Fact
from config import settings


class FDAIngester:
    """
    Ingest FDA drug label data and create facts with embeddings
    """

    def __init__(self):
        self.base_url = settings.fda_api_base_url
        logger.info(f"Loading embedding model: {settings.embedding_model}")
        self.model = SentenceTransformer(settings.embedding_model)
        logger.info("Model loaded successfully")

    async def fetch_drug_labels(self, limit: int = 100, skip: int = 0):
        """Fetch drug labels from openFDA API"""
        url = f"{self.base_url}/drug/label.json?limit={limit}&skip={skip}"
        logger.info(f"Fetching drug labels from openFDA (limit={limit}, skip={skip})...")

        async with httpx.AsyncClient(timeout=30.0) as client:
            try:
                response = await client.get(url)
                response.raise_for_status()
                data = response.json()
                results = data.get('results', [])
                logger.info(f"Fetched {len(results)} drug labels")
                return results
            except Exception as e:
                logger.error(f"Failed to fetch from openFDA: {str(e)}")
                return []

    def extract_facts(self, label: dict) -> list:
        """Extract atomic facts from a drug label"""
        facts = []
        source_version = datetime.now().strftime('%Y-%m-%d')

        # Get drug name
        openfda = label.get('openfda', {})
        drug_names = openfda.get('generic_name', openfda.get('brand_name', ['Unknown']))
        drug_name = drug_names[0] if drug_names else "Unknown"

        # Extract label ID
        label_id = label.get('id', 'unknown')[:16]

        # Extract dosage information
        dosage_texts = label.get('dosage_and_administration', [])
        for idx, dosage in enumerate(dosage_texts[:3]):  # Limit to 3 per drug
            if dosage and len(dosage) > 20:
                facts.append({
                    'fact_id': f"FDA-DOSAGE-{label_id}-{idx}",
                    'statement': dosage[:1000],  # Truncate long text
                    'drug_name': drug_name,
                    'category': 'dosage',
                    'source': 'openFDA/drug/label',
                    'source_version': source_version
                })

        # Extract contraindications
        contraindications = label.get('contraindications', [])
        for idx, contra in enumerate(contraindications[:2]):
            if contra and len(contra) > 20:
                facts.append({
                    'fact_id': f"FDA-CONTRA-{label_id}-{idx}",
                    'statement': contra[:1000],
                    'drug_name': drug_name,
                    'category': 'contraindication',
                    'source': 'openFDA/drug/label',
                    'source_version': source_version
                })

        # Extract warnings
        warnings = label.get('warnings', [])
        for idx, warning in enumerate(warnings[:2]):
            if warning and len(warning) > 20:
                facts.append({
                    'fact_id': f"FDA-WARN-{label_id}-{idx}",
                    'statement': warning[:1000],
                    'drug_name': drug_name,
                    'category': 'warning',
                    'source': 'openFDA/drug/label',
                    'source_version': source_version
                })

        # Extract indications and usage
        indications = label.get('indications_and_usage', [])
        for idx, indication in enumerate(indications[:2]):
            if indication and len(indication) > 20:
                facts.append({
                    'fact_id': f"FDA-INDICATION-{label_id}-{idx}",
                    'statement': indication[:1000],
                    'drug_name': drug_name,
                    'category': 'indication',
                    'source': 'openFDA/drug/label',
                    'source_version': source_version
                })

        return facts

    async def ingest_facts(self, session: AsyncSession, facts: list):
        """Insert facts with embeddings into database"""
        logger.info(f"Ingesting {len(facts)} facts into database...")

        for fact in facts:
            # Generate embedding
            embedding = self.model.encode(fact['statement'])

            # Create Fact object
            fact_obj = Fact(
                fact_id=fact['fact_id'],
                statement=fact['statement'],
                drug_name=fact['drug_name'],
                category=fact['category'],
                domain="pharma",
                source=fact['source'],
                source_version=fact['source_version'],
                embedding=embedding.tolist()
            )

            # Use merge to handle duplicates
            session.add(fact_obj)

        await session.commit()
        logger.info(f"Successfully ingested {len(facts)} facts")

    async def run(self, limit: int = 100):
        """Run the ingestion pipeline"""
        logger.info("=" * 60)
        logger.info("FDA Data Ingestion Pipeline")
        logger.info("=" * 60)

        # Fetch labels from openFDA
        labels = await self.fetch_drug_labels(limit=limit)

        if not labels:
            logger.warning("No labels fetched, exiting")
            return

        # Extract facts from all labels
        all_facts = []
        for label in labels:
            facts = self.extract_facts(label)
            all_facts.extend(facts)

        logger.info(f"Extracted {len(all_facts)} facts from {len(labels)} drug labels")

        # Ingest facts into database
        async with AsyncSessionLocal() as session:
            await self.ingest_facts(session, all_facts)

        logger.info("=" * 60)
        logger.info("Ingestion complete!")
        logger.info(f"Total facts ingested: {len(all_facts)}")
        logger.info("=" * 60)


async def main():
    parser = argparse.ArgumentParser(description='Ingest FDA drug label data')
    parser.add_argument('--limit', type=int, default=100, help='Number of drug labels to fetch (default: 100)')
    args = parser.parse_args()

    ingester = FDAIngester()
    await ingester.run(limit=args.limit)


if __name__ == "__main__":
    asyncio.run(main())
