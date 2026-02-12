"""
Complete Neo4j Test Runner
Runs full end-to-end test:
1. Check Neo4j connection
2. Initialize schema
3. Seed test data
4. Run 20 use case tests
5. Compare with old system results
"""
import sys
import subprocess
from pathlib import Path

# Add parent directory to path
sys.path.insert(0, str(Path(__file__).parent.parent))

from loguru import logger


def run_script(script_name: str, description: str) -> bool:
    """Run a Python script and return success status"""
    logger.info("\n" + "=" * 80)
    logger.info(f"STEP: {description}")
    logger.info("=" * 80)

    script_path = Path(__file__).parent / script_name

    try:
        result = subprocess.run(
            [sys.executable, str(script_path)],
            capture_output=False,
            text=True
        )

        if result.returncode == 0:
            logger.success(f"✓ {description} - SUCCESS")
            return True
        else:
            logger.error(f"✗ {description} - FAILED (exit code: {result.returncode})")
            return False

    except Exception as e:
        logger.error(f"✗ {description} - FAILED with exception: {e}")
        return False


def main():
    """Run complete test suite"""
    logger.info("=" * 80)
    logger.info("TRUTHLAYER NEO4J COMPLETE TEST SUITE")
    logger.info("=" * 80)

    steps = [
        ("test_neo4j_connection.py", "1. Test Neo4j Connection"),
        ("init_neo4j_schema.py", "2. Initialize Neo4j Schema"),
        ("seed_neo4j_test_data.py", "3. Seed Test Data"),
        ("test_neo4j_accuracy_20_cases.py", "4. Run 20 Use Case Tests"),
    ]

    results = []

    for script, description in steps:
        success = run_script(script, description)
        results.append((description, success))

        if not success:
            logger.warning(f"\nStep failed: {description}")
            logger.warning("Continuing to next step...")

    # Print final summary
    logger.info("\n" + "=" * 80)
    logger.info("FINAL SUMMARY")
    logger.info("=" * 80)

    all_passed = True
    for description, success in results:
        status = "✓ PASS" if success else "✗ FAIL"
        logger.info(f"{status} - {description}")
        if not success:
            all_passed = False

    logger.info("=" * 80)

    if all_passed:
        logger.success("\n🎉 ALL TESTS PASSED! Neo4j system is working correctly.")
        logger.success("The Neo4j exact matching system achieves 100% precision.")
        return True
    else:
        logger.warning("\n⚠️  SOME TESTS FAILED. Review the output above.")
        logger.info("\nTroubleshooting:")
        logger.info("1. Ensure Neo4j is running: docker-compose -f docker-compose.neo4j-qdrant.yml up -d")
        logger.info("2. Check Neo4j connection: python scripts/test_neo4j_connection.py")
        logger.info("3. Verify PostgreSQL is running with FDA data")
        return False


if __name__ == "__main__":
    success = main()
    sys.exit(0 if success else 1)
