"""
Debug script to check why Morphine and Metformin have missing data
"""
import sys
import asyncio
from pathlib import Path

sys.path.insert(0, str(Path(__file__).parent.parent))

from sqlalchemy.ext.asyncio import create_async_engine, AsyncSession
from sqlalchemy.orm import sessionmaker
from sqlalchemy import select, func, or_
from loguru import logger

from db.models import Fact
from config import settings


async def debug_missing_drugs():
    """Check if Morphine and Metformin exist in PostgreSQL"""
    logger.info("=" * 100)
    logger.info("DEBUGGING MISSING DRUG DATA")
    logger.info("=" * 100)

    engine_db = create_async_engine(settings.database_url, echo=False)
    async_session = sessionmaker(engine_db, class_=AsyncSession, expire_on_commit=False)

    try:
        async with async_session() as session:
            # Check Morphine variants
            logger.info("\n1. Checking MORPHINE in PostgreSQL...")
            morphine_variants = ['morphine', 'MORPHINE', 'Morphine', 'morphine sulfate']

            for variant in morphine_variants:
                query = select(func.count(Fact.id), Fact.category).where(
                    Fact.drug_name.ilike(f'%{variant}%')
                ).group_by(Fact.category)

                result = await session.execute(query)
                rows = result.all()

                if rows:
                    logger.info(f"\n  Found facts for '{variant}':")
                    for count, category in rows:
                        logger.info(f"    {category}: {count} facts")
                else:
                    logger.warning(f"  No facts found for '{variant}'")

            # Check Metformin
            logger.info("\n2. Checking METFORMIN in PostgreSQL...")
            metformin_variants = ['metformin', 'METFORMIN', 'Metformin']

            for variant in metformin_variants:
                query = select(func.count(Fact.id), Fact.category).where(
                    Fact.drug_name.ilike(f'%{variant}%')
                ).group_by(Fact.category)

                result = await session.execute(query)
                rows = result.all()

                if rows:
                    logger.info(f"\n  Found facts for '{variant}':")
                    for count, category in rows:
                        logger.info(f"    {category}: {count} facts")
                else:
                    logger.warning(f"  No facts found for '{variant}'")

            # Get sample facts for each drug
            logger.info("\n3. Sample MORPHINE facts:")
            query = select(Fact).where(
                Fact.drug_name.ilike('%morphine%')
            ).limit(5)
            result = await session.execute(query)
            morphine_facts = result.scalars().all()

            for fact in morphine_facts:
                logger.info(f"\n  Fact ID: {fact.fact_id}")
                logger.info(f"  Drug Name: '{fact.drug_name}'")
                logger.info(f"  Category: {fact.category}")
                logger.info(f"  Statement: {fact.statement[:200]}...")
                logger.info(f"  Max Daily MG: {fact.max_daily_mg}")
                logger.info(f"  Tablet Strength MG: {fact.tablet_strength_mg}")

            logger.info("\n4. Sample METFORMIN facts:")
            query = select(Fact).where(
                Fact.drug_name.ilike('%metformin%')
            ).limit(5)
            result = await session.execute(query)
            metformin_facts = result.scalars().all()

            for fact in metformin_facts:
                logger.info(f"\n  Fact ID: {fact.fact_id}")
                logger.info(f"  Drug Name: '{fact.drug_name}'")
                logger.info(f"  Category: {fact.category}")
                logger.info(f"  Statement: {fact.statement[:200]}...")
                logger.info(f"  Max Daily MG: {fact.max_daily_mg}")
                logger.info(f"  Tablet Strength MG: {fact.tablet_strength_mg}")

            # Check all distinct drug names
            logger.info("\n5. Getting ALL distinct drug names from PostgreSQL...")
            query = select(func.distinct(Fact.drug_name)).order_by(Fact.drug_name)
            result = await session.execute(query)
            all_drugs = result.scalars().all()

            logger.info(f"\n  Total distinct drugs in PostgreSQL: {len(all_drugs)}")

            # Check if any contain morphine/metformin
            morphine_drugs = [d for d in all_drugs if d and 'morphine' in d.lower()]
            metformin_drugs = [d for d in all_drugs if d and 'metformin' in d.lower()]

            logger.info(f"\n  Drugs containing 'morphine': {morphine_drugs}")
            logger.info(f"  Drugs containing 'metformin': {metformin_drugs}")

            logger.info("\n" + "=" * 100)
            logger.success("DEBUGGING COMPLETE")
            logger.info("=" * 100)

    except Exception as e:
        logger.error(f"Error: {e}")
        import traceback
        traceback.print_exc()

    finally:
        await engine_db.dispose()


if __name__ == "__main__":
    asyncio.run(debug_missing_drugs())
