"""
Initialize Neo4j schema for TruthLayer knowledge graph
Creates indexes and constraints for fast exact matching
"""
import sys
from pathlib import Path

# Add parent directory to path
sys.path.insert(0, str(Path(__file__).parent.parent))

from core.graph import get_neo4j_client
from loguru import logger


def init_schema():
    """Initialize Neo4j schema with indexes and constraints"""
    logger.info("=" * 60)
    logger.info("Initializing Neo4j Schema")
    logger.info("=" * 60)

    try:
        client = get_neo4j_client()

        # Read schema file
        schema_file = Path(__file__).parent.parent / "core" / "graph" / "schema.cypher"
        if not schema_file.exists():
            logger.error(f"Schema file not found: {schema_file}")
            return False

        with open(schema_file, 'r', encoding='utf-8') as f:
            schema_content = f.read()

        # Extract only CREATE statements (skip comments and examples)
        statements = []
        for line in schema_content.split('\n'):
            line = line.strip()
            if line.startswith('CREATE '):
                statements.append(line.rstrip(';'))

        logger.info(f"Found {len(statements)} schema statements")

        # Execute each statement
        success_count = 0
        for i, statement in enumerate(statements, 1):
            try:
                client.execute_write(statement)
                logger.success(f"[{i}/{len(statements)}] {statement[:80]}...")
                success_count += 1
            except Exception as e:
                # Index/constraint might already exist - this is OK
                if "already exists" in str(e).lower() or "equivalent" in str(e).lower():
                    logger.info(f"[{i}/{len(statements)}] Already exists (skipped)")
                    success_count += 1
                else:
                    logger.error(f"[{i}/{len(statements)}] Failed: {e}")

        # Verify indexes were created
        logger.info("\nVerifying indexes...")
        indexes = client.execute_query("SHOW INDEXES")
        logger.info(f"Total indexes: {len(indexes)}")

        for idx in indexes:
            logger.info(f"  - {idx.get('name', 'unnamed')}: {idx.get('labelsOrTypes', [])} on {idx.get('properties', [])}")

        client.close()

        if success_count == len(statements):
            logger.success("=" * 60)
            logger.success(f"Schema initialized successfully! ({success_count}/{len(statements)} statements)")
            logger.success("=" * 60)
            return True
        else:
            logger.warning(f"Schema partially initialized ({success_count}/{len(statements)} statements)")
            return success_count > 0

    except Exception as e:
        logger.error(f"Schema initialization failed: {e}")
        return False


if __name__ == "__main__":
    success = init_schema()
    sys.exit(0 if success else 1)
