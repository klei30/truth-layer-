"""
Test Neo4j connection and basic operations
"""
import sys
from pathlib import Path

# Add parent directory to path
sys.path.insert(0, str(Path(__file__).parent.parent))

from core.graph import get_neo4j_client
from loguru import logger


def test_connection():
    """Test Neo4j connection"""
    logger.info("=" * 60)
    logger.info("Testing Neo4j connection...")
    logger.info("=" * 60)

    try:
        client = get_neo4j_client()

        # Verify connection
        if client.verify_connection():
            logger.success("PASS: Neo4j connection successful")
        else:
            logger.error("FAIL: Neo4j connection failed")
            return False

        # Test simple query
        result = client.execute_query(
            "RETURN 'Hello from Neo4j!' AS message, 1+1 AS sum"
        )
        logger.info(f"Query result: {result}")

        if result and result[0]["message"] == "Hello from Neo4j!":
            logger.success("PASS: Query execution successful")
        else:
            logger.error("FAIL: Query execution failed")
            return False

        # Test create indexes
        logger.info("Creating indexes...")
        client.create_indexes()
        logger.success("PASS: Indexes created successfully")

        client.close()
        logger.success("=" * 60)
        logger.success("All Neo4j tests passed!")
        logger.success("=" * 60)
        return True

    except Exception as e:
        logger.error(f"=" * 60)
        logger.error(f"FAIL: Neo4j test failed: {e}")
        logger.error(f"=" * 60)
        logger.info("\nNOTE: Ensure Neo4j is installed and running:")
        logger.info("  Docker: docker run -p 7687:7687 -p 7474:7474 -e NEO4J_AUTH=neo4j/truthlayer_neo4j_2024 neo4j:latest")
        logger.info("  Desktop: Download from https://neo4j.com/download/")
        return False


if __name__ == "__main__":
    success = test_connection()
    sys.exit(0 if success else 1)
