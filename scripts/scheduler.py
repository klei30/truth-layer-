"""
TruthLayer Ingestion Scheduler - Simplified Version
Automates FDA data ingestion on a schedule (cron or manual)
Uses existing ingestion scripts (ingest_fda_sample.py, ingest_targeted_drugs.py)
"""

import asyncio
import subprocess
import sys
import logging
from pathlib import Path
from datetime import datetime
from typing import List, Dict, Any, Optional

# Add parent directory to path
sys.path.insert(0, str(Path(__file__).parent.parent))

# Setup logging
logging.basicConfig(
    level=logging.INFO,
    format="%(asctime)s - %(name)s - %(levelname)s - %(message)s",
    handlers=[logging.StreamHandler(), logging.FileHandler("logs/ingestion.log")],
)

logger = logging.getLogger(__name__)


class IngestionScheduler:
    """Scheduler for automated FDA data ingestion"""

    def __init__(self):
        self.project_root = Path(__file__).parent.parent
        self.scripts_dir = self.project_root / "scripts"
        self.logs_dir = self.project_root / "logs"
        self.logs_dir.mkdir(exist_ok=True)

        logger.info("Ingestion Scheduler initialized")

    def run_script(
        self, script_name: str, args: Optional[List[str]] = None
    ) -> Dict[str, Any]:
        """Run an ingestion script"""
        script_path = self.scripts_dir / f"{script_name}.py"

        if not script_path.exists():
            logger.error(f"Script not found: {script_name}")
            return {
                "success": False,
                "script": script_name,
                "error": "Script not found",
                "timestamp": datetime.utcnow().isoformat(),
            }

        logger.info(f"Running ingestion script: {script_name}")
        start_time = datetime.utcnow()

        try:
            # Build command
            cmd = [sys.executable, str(script_path)]
            if args:
                cmd.extend(args)

            # Run script with timeout
            result = subprocess.run(
                cmd, capture_output=True, text=True, timeout=600, encoding="utf-8"
            )

            duration = (datetime.utcnow() - start_time).total_seconds()
            success = result.returncode == 0

            return {
                "success": success,
                "script": script_name,
                "stdout": result.stdout[-1000:] if result.stdout else "",
                "stderr": result.stderr[-500:] if result.stderr else "",
                "duration_seconds": duration,
                "timestamp": datetime.utcnow().isoformat(),
            }

        except subprocess.TimeoutExpired:
            return {
                "success": False,
                "script": script_name,
                "error": "Script timed out after 10 minutes",
                "timestamp": datetime.utcnow().isoformat(),
            }
        except Exception as e:
            logger.error(f"Error running {script_name}: {str(e)}")
            return {
                "success": False,
                "script": script_name,
                "error": str(e),
                "timestamp": datetime.utcnow().isoformat(),
            }

    async def run_scheduled_ingestion(self, scripts: List[str]) -> List[Dict[str, Any]]:
        """Run multiple ingestion scripts"""
        results = []

        for script_name in scripts:
            logger.info(f"Starting ingestion: {script_name}")
            result = self.run_script(script_name)
            results.append(result)

            # Small delay between scripts to avoid overwhelming database
            await asyncio.sleep(5)

        return results

    def get_database_stats(self) -> Dict[str, Any]:
        """Get current database statistics (placeholder)"""
        # This would query the database
        # For now, return hardcoded value
        return {
            "total_facts": 6287,
            "last_ingestion": "manual",
            "auto_ingestion_enabled": False,
        }

    def print_summary(self, results: List[Dict[str, Any]]):
        """Print summary of ingestion results"""
        logger.info("=" * 60)
        logger.info("INGESTION SUMMARY")
        logger.info("=" * 60)

        successful = sum(1 for r in results if r["success"])
        failed = sum(1 for r in results if not r["success"])
        total = len(results)

        logger.info(f"Total Scripts: {total}")
        logger.info(f"Successful: {successful}")
        logger.info(f"Failed: {failed}")

        for result in results:
            status = "SUCCESS" if result["success"] else "FAILED"
            logger.info(f"{status}: {result['script']}")

            if not result["success"]:
                error = result.get("error", "Unknown")
                logger.info(f"  Error: {error}")
                if result.get("duration_seconds"):
                    logger.info(f"  Duration: {result['duration_seconds']:.1f}s")

        logger.info("=" * 60)

        return {
            "total": total,
            "successful": successful,
            "failed": failed,
            "success_rate": (successful / total * 100) if total > 0 else 0,
        }


async def main():
    """Main entry point"""
    import argparse

    parser = argparse.ArgumentParser(
        description="TruthLayer Ingestion Scheduler",
        formatter_class=argparse.RawDescriptionHelpFormatter,
    )

    parser.add_argument(
        "--mode",
        choices=["daily", "full", "stats", "test"],
        default="daily",
        help="Ingestion mode: daily (default), full refresh, stats, or test",
    )

    parser.add_argument(
        "--limit",
        type=int,
        default=100,
        help="Number of drug labels to fetch from openFDA (default: 100)",
    )

    parser.add_argument(
        "--dry-run",
        action="store_true",
        help="Show what would happen without actually running scripts",
    )

    args = parser.parse_args()

    scheduler = IngestionScheduler()

    if args.dry_run:
        logger.info("=" * 60)
        logger.info("DRY RUN MODE - No scripts will be executed")
        logger.info("=" * 60)
        logger.info(f"Mode: {args.mode}")
        logger.info(f"Limit: {args.limit}")
        logger.info("Targeted Drugs: Not specified")
        return

    if args.mode == "stats":
        # Only show database stats
        logger.info("=" * 60)
        logger.info("DATABASE STATISTICS")
        logger.info("=" * 60)

        stats = scheduler.get_database_stats()

        for key, value in stats.items():
            logger.info(f"{key}: {value}")

        logger.info("=" * 60)
        return

    elif args.mode == "daily":
        # Daily mode: Run sample ingestion
        logger.info("=" * 60)
        logger.info("RUNNING DAILY INGESTION MODE")
        logger.info("=" * 60)

        # Build args
        ingest_args = ["--limit", str(args.limit)]

        # Run sample ingestion
        logger.info("Running sample FDA data ingestion...")
        result = scheduler.run_script("ingest_fda_sample", args=ingest_args)

        # Print result
        if result["success"]:
            logger.info("✅ Sample ingestion completed successfully")
        else:
            logger.error(
                f"❌ Sample ingestion failed: {result.get('error', 'Unknown')}"
            )

        logger.info("=" * 60)
        logger.info("DAILY INGESTION COMPLETE")
        logger.info("=" * 60)

    elif args.mode == "full":
        # Full mode: Run targeted drug ingestion
        logger.info("=" * 60)
        logger.info("RUNNING FULL INGESTION MODE")
        logger.info("=" * 60)

        # Run full ingestion
        logger.info("Running targeted drug ingestion...")
        result = scheduler.run_script("ingest_targeted_drugs")

        # Print result
        if result["success"]:
            logger.info("✅ Full ingestion completed successfully")
        else:
            logger.error(f"❌ Full ingestion failed: {result.get('error', 'Unknown')}")

        logger.info("=" * 60)
        logger.info("FULL INGESTION COMPLETE")
        logger.info("=" * 60)

    elif args.mode == "test":
        # Test mode: Test OpenFDA connection
        logger.info("=" * 60)
        logger.info("TESTING OPENFDA API CONNECTION")
        logger.info("=" * 60)

        # Import test function
        from airbyte_openfda_source import test_connection

        success = test_connection()

        if success:
            logger.info("✅ OpenFDA API connection successful")
            logger.info("Next steps:")
            logger.info("1. Install PyAirbyte: pip install airbyte-cdk")
            logger.info("2. Add OpenFDA source to Airbyte UI")
            logger.info("3. Configure PostgreSQL destination in Airbyte")
            logger.info("4. Set up daily sync schedule")
        else:
            logger.error("❌ OpenFDA API connection failed")
            logger.info("Please check:")
            logger.info("1. Network connectivity")
            logger.info("2. OpenFDA API status: https://open.fda.gov/")
            logger.info("3. Rate limiting (240 req/min)")
            logger.info("4. API documentation: https://open.fda.gov/apis/")

        logger.info("=" * 60)
    else:
        logger.error(f"Unknown mode: {args.mode}")
        logger.info("Use --mode daily, full, stats, or test")


if __name__ == "__main__":
    asyncio.run(main())
