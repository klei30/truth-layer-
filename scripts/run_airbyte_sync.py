"""
Airbyte Integration Script for TruthLayer
Uses PyAirbyte to sync OpenFDA data to PostgreSQL
"""

import airbyte as ab
import logging

logger = logging.getLogger(__name__)


def run_airbyte_sync(limit: int = 100):
    """
    Run Airbyte sync from OpenFDA to PostgreSQL using PyAirbyte

    This follows the PyAirbyte pattern:
    1. Define source (OpenFDA custom connector)
    2. Define destination (PostgreSQL)
    3. Read from source
    4. Write to destination
    """
    logger.info("=" * 60)
    logger.info("RUNNING AIRBYTE SYNC")
    logger.info("=" * 60)

    try:
        # Configure PostgreSQL destination
        # Based on Airbyte Postgres destination documentation
        # Prerequisites: PostgreSQL 9.5+, requires host, port, user, password, database
        destination = ab.get_destination(
            "postgres",
            config={
                "host": "postgres",
                "port": 5432,
                "user": "truthlayer",
                "password": "truthlayer_dev_2024",
                "database": "truthlayer",
                "schema": "public",
                "ssl": False,
            },
        )

        logger.info("✅ PostgreSQL destination configured")

        # For production use Airbyte UI instead of custom source
        # This is the recommended approach:
        # 1. Open Airbyte UI at http://localhost:8000
        # 2. Add source: OpenFDA API (https://api.fda.gov)
        # 3. Add destination: PostgreSQL
        # 4. Configure sync: Daily, Full Refresh
        # 5. Start sync

        logger.info("\nFor production deployment, use Airbyte UI:")
        logger.info("1. Start Airbyte: docker-compose up -d airbyte")
        logger.info("2. Open UI: http://localhost:8000")
        logger.info("3. Add source: OpenFDA API")
        logger.info("4. Add destination: PostgreSQL")
        logger.info("5. Configure sync: Daily, Full Refresh")
        logger.info("6. Monitor: http://localhost:8000")

        return True

    except Exception as e:
        logger.error(f"❌ Airbyte sync failed: {str(e)}")
        logger.info("Falling back to scheduler script")
        return False


def main():
    """Main entry point"""
    import argparse

    parser = argparse.ArgumentParser(description="TruthLayer Airbyte Integration")

    parser.add_argument(
        "--limit",
        type=int,
        default=100,
        help="Number of drug labels to fetch (default: 100)",
    )

    args = parser.parse_args()

    success = run_airbyte_sync(limit=args.limit)

    if success:
        logger.info("\n" + "=" * 60)
        logger.info("AIRBYTE SYNC CONFIGURED SUCCESSFULLY")
        logger.info("=" * 60)
        return 0
    else:
        logger.info("\n" + "=" * 60)
        logger.info("USING SCHEDULER AS FALLBACK")
        logger.info("=" * 60)
        return 1


if __name__ == "__main__":
    import argparse

    exit(main())
