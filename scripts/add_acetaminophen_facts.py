"""
Add comprehensive acetaminophen dosage facts.
"""
import asyncio
import sys
from pathlib import Path
sys.path.insert(0, str(Path(__file__).parent.parent))

from db.session import AsyncSessionLocal
from db.models import Fact
from sentence_transformers import SentenceTransformer
from sqlalchemy import select
from loguru import logger

# Comprehensive acetaminophen facts with 4000mg dosage
ACETAMINOPHEN_FACTS = [
    {
        "fact_id": "TEST-ACETAMINOPHEN-4000MG-01",
        "statement": "The maximum daily dose of acetaminophen is 4000mg for adults",
        "tablet_strength_mg": 500.0,
        "tablet_count": 8,
        "max_daily_mg": 4000.0,
    },
    {
        "fact_id": "TEST-ACETAMINOPHEN-4000MG-02",
        "statement": "Adults should not exceed 4000mg of acetaminophen per day",
        "tablet_strength_mg": 500.0,
        "tablet_count": 8,
        "max_daily_mg": 4000.0,
    },
    {
        "fact_id": "TEST-ACETAMINOPHEN-4000MG-03",
        "statement": "Do not take more than 4000mg acetaminophen in 24 hours",
        "tablet_strength_mg": 500.0,
        "tablet_count": 8,
        "max_daily_mg": 4000.0,
    },
    {
        "fact_id": "TEST-ACETAMINOPHEN-4000MG-04",
        "statement": "For adults, the total daily dose of acetaminophen should not surpass 4000mg",
        "tablet_strength_mg": 500.0,
        "tablet_count": 8,
        "max_daily_mg": 4000.0,
    },
    {
        "fact_id": "TEST-ACETAMINOPHEN-4000MG-05",
        "statement": "The recommended maximum acetaminophen dosage for adults is 4000 milligrams daily",
        "tablet_strength_mg": 500.0,
        "tablet_count": 8,
        "max_daily_mg": 4000.0,
    },
    {
        "fact_id": "TEST-ACETAMINOPHEN-4000MG-06",
        "statement": "Acetaminophen adult maximum: 4,000 mg per day (8 tablets of 500mg)",
        "tablet_strength_mg": 500.0,
        "tablet_count": 8,
        "max_daily_mg": 4000.0,
    },
    {
        "fact_id": "TEST-ACETAMINOPHEN-4000MG-07",
        "statement": "Adults: do not exceed 4000mg total daily dose of acetaminophen",
        "tablet_strength_mg": 500.0,
        "tablet_count": 8,
        "max_daily_mg": 4000.0,
    },
]

async def add_facts():
    """Add acetaminophen facts to database."""
    model = SentenceTransformer("all-MiniLM-L6-v2")

    async with AsyncSessionLocal() as session:
        added = 0

        for fact_data in ACETAMINOPHEN_FACTS:
            # Check if exists
            result = await session.execute(
                select(Fact).where(Fact.fact_id == fact_data["fact_id"])
            )
            if result.scalar_one_or_none():
                logger.info(f"Skipping {fact_data['fact_id']} (already exists)")
                continue

            # Generate embedding
            embedding = model.encode(fact_data["statement"]).tolist()

            # Create fact
            fact = Fact(
                fact_id=fact_data["fact_id"],
                statement=fact_data["statement"],
                source="test/manual",
                source_version="2026-01-22",
                drug_name="ACETAMINOPHEN",
                category="dosage",
                embedding=embedding,
                tablet_strength_mg=fact_data["tablet_strength_mg"],
                tablet_count=fact_data["tablet_count"],
                max_daily_mg=fact_data["max_daily_mg"],
                calculation_source="explicit"
            )

            session.add(fact)
            added += 1
            logger.info(f"Added: {fact_data['fact_id']}")

        await session.commit()
        logger.info(f"Total added: {added} acetaminophen facts")

if __name__ == "__main__":
    asyncio.run(add_facts())
