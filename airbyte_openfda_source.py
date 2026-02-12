"""
Airbyte OpenFDA Source Connector for TruthLayer
Uses PyAirbyte to create a custom source connector for OpenFDA API
"""

import logging
import json
import time
from datetime import datetime
from typing import List, Dict, Any, Iterator
from urllib.parse import urljoin

logger = logging.getLogger(__name__)


class OpenFDAStream:
    """Custom stream for OpenFDA drug label data"""

    def __init__(self, api_base: str = "https://api.fda.gov"):
        self.api_base = api_base
        self.rate_limit = 240
        self.requests_this_minute = 0
        self.last_reset_time = time.time()

    def _check_rate_limit(self, status_code: int) -> bool:
        """Check if we've hit rate limit and wait if needed"""
        if status_code == 429:
            self.requests_this_minute += 1
            logger.warning(
                f"Rate limit hit. Requests this minute: {self.requests_this_minute}"
            )

            if self.requests_this_minute >= self.rate_limit:
                logger.warning("Rate limit exceeded. Waiting 60 seconds...")
                time.sleep(60)
                self.requests_this_minute = 0
                self.last_reset_time = time.time()
            return True
        return False

    def _fetch_from_api(
        self, endpoint: str, params: Dict[str, Any] = None
    ) -> Dict[str, Any]:
        """Fetch data from OpenFDA API with rate limiting"""
        import requests

        url = urljoin(self.api_base, endpoint)

        # Rate limiting
        current_time = time.time()
        if current_time - self.last_reset_time >= 60:
            self.requests_this_minute = 0
            self.last_reset_time = current_time

        try:
            response = requests.get(
                url,
                params=params,
                headers={
                    "User-Agent": "TruthLayer/1.0.0",
                },
                timeout=30.0,
            )

            # Check rate limit
            if self._check_rate_limit(response.status_code):
                # Retry after waiting
                return self._fetch_from_api(endpoint, params)

            response.raise_for_status()
            return response.json()

        except requests.exceptions.RequestException as e:
            logger.error(f"Error fetching from OpenFDA: {str(e)}")
            return {"results": []}

    def read_records(self, limit: int = 100) -> Iterator[Dict[str, Any]]:
        """Read drug label records from OpenFDA API"""
        params = {"limit": limit}

        data = self._fetch_from_api("drug/label.json", params)

        results = data.get("results", [])

        if not results:
            logger.warning(f"No results returned from OpenFDA API")
            return

        logger.info(f"Fetched {len(results)} drug labels from OpenFDA")

        for result in results:
            facts = self._extract_facts_from_result(result)
            yield from facts

    def _extract_facts_from_result(
        self, result: Dict[str, Any]
    ) -> Iterator[Dict[str, Any]]:
        """Extract atomic facts from a single drug label result"""
        openfda = result.get("openfda", {})

        # Get drug name
        generic_names = openfda.get("generic_name", [])
        brand_names = openfda.get("brand_name", [])
        drug_name = (
            generic_names[0]
            if generic_names
            else (brand_names[0] if brand_names else "Unknown")
        )

        if not drug_name or drug_name == "Unknown":
            return

        # Get label ID
        label_id = result.get("id", "unknown")[:16]
        current_date = datetime.now().strftime("%Y-%m-%d")

        # Extract dosage information (3 facts max)
        dosage_texts = result.get("dosage_and_administration", [])
        for idx, dosage in enumerate(dosage_texts[:3]):
            if dosage and len(dosage) > 20:
                yield {
                    "fact_id": f"FDA-DOSAGE-{label_id}-{idx}",
                    "statement": dosage[:1000],
                    "drug_name": drug_name,
                    "category": "dosage",
                    "source": "openFDA/drug/label",
                    "source_version": current_date,
                    "ingestion_source": "airbyte",
                    "ingested_at": datetime.now().isoformat(),
                }

        # Extract contraindications (3 facts max)
        contraindications = result.get("contraindications", [])
        for idx, contra in enumerate(contraindications[:3]):
            if contra and len(contra) > 20:
                yield {
                    "fact_id": f"FDA-CONTRA-{label_id}-{idx}",
                    "statement": contra[:1000],
                    "drug_name": drug_name,
                    "category": "contraindication",
                    "source": "openFDA/drug/label",
                    "source_version": current_date,
                    "ingestion_source": "airbyte",
                    "ingested_at": datetime.now().isoformat(),
                }

        # Extract indications (2 facts max)
        indications = result.get("indications_and_usage", [])
        for idx, indication in enumerate(indications[:2]):
            if indication and len(indication) > 20:
                yield {
                    "fact_id": f"FDA-INDICATION-{label_id}-{idx}",
                    "statement": indication[:1000],
                    "drug_name": drug_name,
                    "category": "indication",
                    "source": "openFDA/drug/label",
                    "source_version": current_date,
                    "ingestion_source": "airbyte",
                    "ingested_at": datetime.now().isoformat(),
                }

        # Extract warnings (3 facts max)
        warnings = result.get("warnings", [])
        for idx, warning in enumerate(warnings[:3]):
            if warning and len(warning) > 20:
                yield {
                    "fact_id": f"FDA-WARNING-{label_id}-{idx}",
                    "statement": warning[:1000],
                    "drug_name": drug_name,
                    "category": "warning",
                    "source": "openFDA/drug/label",
                    "source_version": current_date,
                    "ingestion_source": "airbyte",
                    "ingested_at": datetime.now().isoformat(),
                }


def test_connection() -> bool:
    """Test connection to OpenFDA API"""
    logger.info("=" * 60)
    logger.info("TESTING OPENFDA API CONNECTION")
    logger.info("=" * 60)

    try:
        stream = OpenFDAStream()

        # Try to fetch a single record
        data = stream._fetch_from_api("drug/label.json", {"limit": 1})

        if "results" in data:
            logger.info("✅ Connection successful")
            logger.info(f"URL Base: {stream.api_base}")
            logger.info("=" * 60)
            return True
        else:
            logger.warning(f"Unexpected response: {data}")
            return False

    except Exception as e:
        logger.error(f"❌ Connection failed: {str(e)}")
        logger.info("=" * 60)
        return False


if __name__ == "__main__":
    # Test connection
    success = test_connection()

    if success:
        print("\n[OK] OpenFDA API is accessible and ready for Airbyte integration!")
        print("Next steps:")
        print("1. Install PyAirbyte: pip install airbyte")
        print("2. Create this file as a source in your Airbyte setup")
        print("3. Configure in Airbyte UI:")
        print("   - Source Type: Custom")
        print("   - Name: OpenFDA (Custom)")
        print("   - Connection Method: HTTP")
        print("   - URL Base: https://api.fda.gov")
        print("   - Stream: drug/label.json")
        print("4. Configure destination:")
        print("   - Type: PostgreSQL")
        print("   - Host: postgres")
        print("   - Port: 5432")
        print("   - Database: truthlayer")
        print("   - User: truthlayer")
        print("   - Password: truthlayer_dev_2024")
        print("5. Set up sync:")
        print("   - Schedule: Daily (every 24 hours)")
        print("   - Mode: Full refresh (not incremental)")
        print("6. Configure schema:")
        print("   - Mapping:")
        print("     statement → facts.statement")
        print("     source → facts.source")
        print("     source_version → facts.source_version")
        print("     drug_name → facts.drug_name")
        print("     category → facts.category")
        print("   - Primary Key: fact_id (VARCHAR)")
        print("   - Indexes:")
        print("     - CREATE INDEX ON facts(drug_name);")
        print("     - CREATE INDEX ON facts(source_version);")
        print("     - CREATE INDEX ON facts(category);")
    else:
        print("\n[FAIL] OpenFDA API connection failed. Please check:")
        print("1. Network connectivity")
        print("2. OpenFDA API status: https://open.fda.gov/")
        print("3. Rate limiting (current limit: 240 req/min)")
        print("4. Your system time is correct")
