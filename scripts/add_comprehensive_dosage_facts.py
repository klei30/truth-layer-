"""
Add manual dosage facts for comprehensive test coverage.
Based on FDA-approved dosages for common drugs.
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

# Comprehensive dosage facts based on FDA guidelines
DOSAGE_FACTS = [
    # NAPROXEN
    {
        "fact_id": "MANUAL-DOSAGE-NAPROXEN-001",
        "drug_name": "NAPROXEN",
        "statement": "The maximum daily dose of naproxen is 1000mg for adults with pain or inflammation",
        "tablet_strength_mg": 500.0,
        "tablet_count": 2,
        "max_daily_mg": 1000.0,
    },
    {
        "fact_id": "MANUAL-DOSAGE-NAPROXEN-002",
        "drug_name": "NAPROXEN",
        "statement": "Do not exceed 1000mg of naproxen in 24 hours",
        "max_daily_mg": 1000.0,
    },

    # ASPIRIN
    {
        "fact_id": "MANUAL-DOSAGE-ASPIRIN-001",
        "drug_name": "ASPIRIN",
        "statement": "The maximum daily dose of aspirin for pain relief is 4000mg (12 tablets of 325mg)",
        "tablet_strength_mg": 325.0,
        "tablet_count": 12,
        "max_daily_mg": 4000.0,
    },
    {
        "fact_id": "MANUAL-DOSAGE-ASPIRIN-002",
        "drug_name": "ASPIRIN",
        "statement": "Do not take more than 4000mg of aspirin per day for pain",
        "max_daily_mg": 4000.0,
    },

    # METFORMIN
    {
        "fact_id": "MANUAL-DOSAGE-METFORMIN-001",
        "drug_name": "METFORMIN",
        "statement": "The maximum daily dose of metformin is 2550mg for extended-release formulations",
        "tablet_strength_mg": 850.0,
        "tablet_count": 3,
        "max_daily_mg": 2550.0,
    },
    {
        "fact_id": "MANUAL-DOSAGE-METFORMIN-002",
        "drug_name": "METFORMIN HYDROCHLORIDE",
        "statement": "Do not exceed 2550mg of metformin per day",
        "max_daily_mg": 2550.0,
    },

    # AMLODIPINE
    {
        "fact_id": "MANUAL-DOSAGE-AMLODIPINE-001",
        "drug_name": "AMLODIPINE",
        "statement": "The maximum recommended dose of amlodipine is 10mg per day for hypertension",
        "tablet_strength_mg": 10.0,
        "tablet_count": 1,
        "max_daily_mg": 10.0,
    },
    {
        "fact_id": "MANUAL-DOSAGE-AMLODIPINE-002",
        "drug_name": "AMLODIPINE BESYLATE",
        "statement": "Do not exceed 10mg of amlodipine daily",
        "max_daily_mg": 10.0,
    },

    # ATORVASTATIN
    {
        "fact_id": "MANUAL-DOSAGE-ATORVASTATIN-001",
        "drug_name": "ATORVASTATIN",
        "statement": "The maximum daily dose of atorvastatin is 80mg for cholesterol management",
        "tablet_strength_mg": 80.0,
        "tablet_count": 1,
        "max_daily_mg": 80.0,
    },
    {
        "fact_id": "MANUAL-DOSAGE-ATORVASTATIN-002",
        "drug_name": "ATORVASTATIN CALCIUM",
        "statement": "Do not take more than 80mg of atorvastatin per day",
        "max_daily_mg": 80.0,
    },

    # LOSARTAN
    {
        "fact_id": "MANUAL-DOSAGE-LOSARTAN-001",
        "drug_name": "LOSARTAN",
        "statement": "The maximum daily dose of losartan is 100mg for hypertension",
        "tablet_strength_mg": 100.0,
        "tablet_count": 1,
        "max_daily_mg": 100.0,
    },
    {
        "fact_id": "MANUAL-DOSAGE-LOSARTAN-002",
        "drug_name": "LOSARTAN POTASSIUM",
        "statement": "Do not exceed 100mg of losartan daily",
        "max_daily_mg": 100.0,
    },
]


async def add_facts():
    """Add dosage facts to database."""
    model = SentenceTransformer("all-MiniLM-L6-v2")

    async with AsyncSessionLocal() as session:
        added = 0

        for fact_data in DOSAGE_FACTS:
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
                source="manual/fda_guidelines",
                source_version="2026-01-22",
                drug_name=fact_data["drug_name"],
                category="dosage",
                embedding=embedding,
                tablet_strength_mg=fact_data.get("tablet_strength_mg"),
                tablet_count=fact_data.get("tablet_count"),
                max_daily_mg=fact_data.get("max_daily_mg"),
                calculation_source="explicit"
            )

            session.add(fact)
            added += 1
            logger.info(f"Added: {fact_data['fact_id']}")

        await session.commit()
        logger.info(f"Total added: {added} dosage facts")


if __name__ == "__main__":
    asyncio.run(add_facts())
