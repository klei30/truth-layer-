"""
Add test facts with calculated dosages to validate the system.
"""
import asyncio
import sys
from pathlib import Path
sys.path.insert(0, str(Path(__file__).parent.parent))

from db.session import AsyncSessionLocal
from db.models import Fact
from sentence_transformers import SentenceTransformer
from sqlalchemy import select
import hashlib
from loguru import logger

async def add_test_facts():
    """Add test facts with dosage calculations."""
    model = SentenceTransformer("all-MiniLM-L6-v2")

    test_facts = [
        {
            "drug_name": "IBUPROFEN",
            "statement": "For prescription strength ibuprofen 800mg tablets, the maximum recommended daily dose is 3200mg (4 tablets per day)",
            "category": "dosage",
            "tablet_strength_mg": 800.0,
            "tablet_count": 4,
            "max_daily_mg": 3200.0,
            "calculation_source": "explicit"
        },
        {
            "drug_name": "IBUPROFEN",
            "statement": "Prescription ibuprofen: Do not exceed 4 tablets of 800mg in 24 hours",
            "category": "dosage",
            "tablet_strength_mg": 800.0,
            "tablet_count": 4,
            "max_daily_mg": 3200.0,
            "calculation_source": "calculated"
        },
        {
            "drug_name": "ACETAMINOPHEN",
            "statement": "The maximum daily dose of acetaminophen is 4000mg for adults (8 tablets of 500mg)",
            "category": "dosage",
            "tablet_strength_mg": 500.0,
            "tablet_count": 8,
            "max_daily_mg": 4000.0,
            "calculation_source": "explicit"
        },
    ]

    async with AsyncSessionLocal() as session:
        added = 0
        for fact_data in test_facts:
            # Generate fact_id
            fact_hash = hashlib.md5(fact_data["statement"].encode()).hexdigest()[:8]
            fact_id = f"TEST-{fact_data['category'].upper()}-{fact_data['drug_name']}-{fact_hash}"

            # Check if exists
            result = await session.execute(
                select(Fact).where(Fact.fact_id == fact_id)
            )
            if result.scalar_one_or_none():
                logger.info(f"Fact already exists: {fact_id}")
                continue

            # Create embedding
            embedding = model.encode(fact_data["statement"]).tolist()

            # Create fact
            fact = Fact(
                fact_id=fact_id,
                statement=fact_data["statement"],
                source="test/manual",
                source_version="2026-01-22",
                drug_name=fact_data["drug_name"],
                category=fact_data["category"],
                embedding=embedding,
                tablet_strength_mg=fact_data.get("tablet_strength_mg"),
                tablet_count=fact_data.get("tablet_count"),
                max_daily_mg=fact_data.get("max_daily_mg"),
                calculation_source=fact_data.get("calculation_source")
            )

            session.add(fact)
            added += 1
            logger.info(f"Added: {fact_id}")

        await session.commit()
        logger.info(f"\nTotal added: {added} test facts")

        # Verify
        result = await session.execute(
            select(Fact).where(
                Fact.drug_name == 'IBUPROFEN',
                Fact.max_daily_mg == 3200.0
            )
        )
        facts = result.scalars().all()
        logger.info(f"\nIbuprofen 3200mg facts in database: {len(facts)}")
        for f in facts:
            logger.info(f"  {f.fact_id}: {f.statement[:80]}...")

if __name__ == "__main__":
    asyncio.run(add_test_facts())
