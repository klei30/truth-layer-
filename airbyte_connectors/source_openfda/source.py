"""
Airbyte OpenFDA Source Connector for TruthLayer
Built using Airbyte Python CDK following official documentation
https://docs.airbyte.com/platform/connector-development/cdk-python/http-streams
"""

from typing import Any, Dict, Iterable, Mapping, List
import requests
from airbyte_cdk import Source, Stream, Trace
from airbyte_cdk.models import AirbyteMessage, Type, AirbyteStateMessage
import logging
from datetime import datetime

logger = logging.getLogger(__name__)


class DrugLabelsStream(Stream):
    """
    Stream for OpenFDA drug labels data

    Follows Airbyte CDK HTTP Stream pattern:
    - Extends Stream base class
    - Uses HTTP requests
    - Implements parse_response to yield AirbyteRecordMessages
    """

    def __init__(self, config: Mapping[str, Any], **kwargs):
        """
        Initialize the stream

        Args:
            config: Connector configuration dictionary
        """
        super().__init__(**kwargs)
        self.url_base = config.get("url_base", "https://api.fda.gov")
        self.rate_limit = config.get("rate_limit", 240)
        self.limit = config.get("limit", 100)
        self.requests_this_minute = 0
        self.last_reset_time = None

    @property
    def name(self) -> str:
        """Stream name (must match schema file name)"""
        return "drug_labels"

    @property
    def primary_key(self) -> str:
        """Primary key field"""
        return "fact_id"

    def get_json_schema(self) -> Dict[str, Any]:
        """
        Define JSON schema for stream output

        This schema describes the structure of records emitted by this stream.
        Airbyte will use this to create appropriate database tables.
        """
        return {
            "$schema": "http://json-schema.org/draft-07/schema#",
            "type": "object",
            "properties": {
                "fact_id": {
                    "type": "string",
                    "description": "Unique identifier for the fact",
                },
                "statement": {
                    "type": "string",
                    "description": "The FDA fact statement",
                },
                "drug_name": {
                    "type": "string",
                    "description": "Drug name associated with the fact",
                },
                "category": {
                    "type": "string",
                    "description": "Category of the fact (dosage, warning, etc.)",
                },
                "source": {
                    "type": "string",
                    "description": "Source of the data (openFDA/drug/label)",
                },
                "source_version": {
                    "type": "string",
                    "description": "Version/date of the source data",
                },
                "ingestion_source": {
                    "type": "string",
                    "default": "airbyte",
                    "description": "Method used to ingest the data",
                },
                "ingested_at": {
                    "type": "string",
                    "format": "date-time",
                    "description": "Timestamp when the data was ingested",
                },
                "dataset_version": {
                    "type": "string",
                    "description": "Version identifier for the dataset",
                },
            },
        }

    def _check_rate_limit(self, status_code: int) -> bool:
        """
        Check and handle rate limiting

        OpenFDA allows 240 requests/minute. We'll track and wait if needed.
        """
        import time

        current_time = time.time()

        # Reset counter after a minute
        if self.last_reset_time is None or current_time - self.last_reset_time >= 60:
            self.requests_this_minute = 0
            self.last_reset_time = current_time

        # Check if we hit rate limit
        if status_code == 429:
            logger.warning(
                f"Rate limit hit. Requests this minute: {self.requests_this_minute}"
            )
            if self.requests_this_minute >= self.rate_limit:
                wait_time = 60 - (current_time - self.last_reset_time)
                logger.info(f"Waiting {wait_time:.1f} seconds for rate limit reset")
                time.sleep(wait_time)
                self.requests_this_minute = 0
                self.last_reset_time = time.time()
            return True

        self.requests_this_minute += 1
        return False

    def parse_response(
        self,
        response: requests.Response,
        stream_state: Mapping[str, Any],
        stream_slice: Mapping[str, Any],
    ) -> Iterable[AirbyteMessage]:
        """
        Parse API response and yield AirbyteRecordMessages

        This is where we extract data from OpenFDA JSON response and
        transform it into Airbyte format.

        Args:
            response: HTTP response object
            stream_state: Current stream state
            stream_slice: Current stream slice configuration

        Yields:
            AirbyteMessage objects containing records
        """
        try:
            # Parse JSON response
            data = response.json()
            results = data.get("results", [])

            logger.info(f"Fetched {len(results)} drug labels from OpenFDA")

            current_time = datetime.now().isoformat()

            # Process each drug label and extract facts
            for result in results:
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
                    continue

                # Get label ID
                label_id = result.get("id", "unknown")[:16]

                # Extract dosage information (up to 3 facts)
                dosage_texts = result.get("dosage_and_administration", [])
                for idx, dosage in enumerate(dosage_texts[:3]):
                    if dosage and len(dosage) > 20:
                        yield AirbyteMessage(
                            type=Type.RECORD,
                            record={
                                "fact_id": f"FDA-DOSAGE-{label_id}-{idx}",
                                "statement": dosage[:1000],
                                "drug_name": drug_name,
                                "category": "dosage",
                                "source": "openFDA/drug/label",
                                "source_version": datetime.now().strftime("%Y-%m-%d"),
                                "ingestion_source": "airbyte",
                                "ingested_at": current_time,
                                "dataset_version": "1.0",
                            },
                        )

                # Extract contraindications (up to 3 facts)
                contraindications = result.get("contraindications", [])
                for idx, contra in enumerate(contraindications[:3]):
                    if contra and len(contra) > 20:
                        yield AirbyteMessage(
                            type=Type.RECORD,
                            record={
                                "fact_id": f"FDA-CONTRA-{label_id}-{idx}",
                                "statement": contra[:1000],
                                "drug_name": drug_name,
                                "category": "contraindication",
                                "source": "openFDA/drug/label",
                                "source_version": datetime.now().strftime("%Y-%m-%d"),
                                "ingestion_source": "airbyte",
                                "ingested_at": current_time,
                                "dataset_version": "1.0",
                            },
                        )

                # Extract indications (up to 2 facts)
                indications = result.get("indications_and_usage", [])
                for idx, indication in enumerate(indications[:2]):
                    if indication and len(indication) > 20:
                        yield AirbyteMessage(
                            type=Type.RECORD,
                            record={
                                "fact_id": f"FDA-INDICATION-{label_id}-{idx}",
                                "statement": indication[:1000],
                                "drug_name": drug_name,
                                "category": "indication",
                                "source": "openFDA/drug/label",
                                "source_version": datetime.now().strftime("%Y-%m-%d"),
                                "ingestion_source": "airbyte",
                                "ingested_at": current_time,
                                "dataset_version": "1.0",
                            },
                        )

                # Extract warnings (up to 3 facts)
                warnings = result.get("warnings", [])
                for idx, warning in enumerate(warnings[:3]):
                    if warning and len(warning) > 20:
                        yield AirbyteMessage(
                            type=Type.RECORD,
                            record={
                                "fact_id": f"FDA-WARNING-{label_id}-{idx}",
                                "statement": warning[:1000],
                                "drug_name": drug_name,
                                "category": "warning",
                                "source": "openFDA/drug/label",
                                "source_version": datetime.now().strftime("%Y-%m-%d"),
                                "ingestion_source": "airbyte",
                                "ingested_at": current_time,
                                "dataset_version": "1.0",
                            },
                        )

            logger.info(f"Extracted facts from {len(results)} drug labels")

        except Exception as e:
            logger.error(f"Error parsing response: {e}")
            yield AirbyteMessage(
                type=Type.ERROR, record={"error": str(e), "stream": self.name}
            )


class SourceOpenFDA(Source):
    """
    Airbyte Source for OpenFDA Drug Labels

    Implements the Airbyte Source interface using Python CDK.
    This connector follows Airbyte specification and best practices.
    """

    def __init__(self):
        """Initialize the source"""
        super().__init__()
        logger.info("OpenFDA Source initialized")

    def check_connection(
        self, logger: logging.Logger, config: Mapping[str, Any]
    ) -> None:
        """
        Check if connection to OpenFDA API is possible

        Args:
            logger: Logger instance
            config: Connector configuration
        """
        try:
            url_base = config.get("url_base", "https://api.fda.gov")
            url = f"{url_base}/drug/label.json?limit=1"

            response = requests.get(url, timeout=10.0)

            if response.status_code == 200:
                logger.info("OpenFDA connection check: SUCCESS")
            else:
                logger.warning(
                    f"OpenFDA connection check returned status {response.status_code}"
                )

        except Exception as e:
            logger.error(f"OpenFDA connection check failed: {e}")

    def streams(self, config: Mapping[str, Any]) -> List[Stream]:
        """
        Return list of available streams

        Args:
            config: Connector configuration

        Returns:
            List of Stream objects
        """
        return [DrugLabelsStream(config=config)]

    def spec(self, logger: logging.Logger) -> Dict[str, Any]:
        """
        Return connector specification

        This defines the configuration schema for the connector.

        Args:
            logger: Logger instance

        Returns:
            JSON schema for connector configuration
        """
        return {
            "type": "object",
            "title": "OpenFDA Drug Labels Source",
            "description": "Extracts drug label information from OpenFDA API and converts to atomic facts",
            "connectionSpecification": {
                "type": "object",
                "title": "OpenFDA API Configuration",
                "required": [],
                "properties": {
                    "url_base": {
                        "type": "string",
                        "title": "API Base URL",
                        "default": "https://api.fda.gov",
                        "pattern": "https?://.*",
                        "description": "The base URL for the OpenFDA API",
                    },
                    "rate_limit": {
                        "type": "integer",
                        "title": "Rate Limit (requests/minute)",
                        "default": 240,
                        "description": "Maximum number of requests per minute (OpenFDA limit)",
                    },
                    "limit": {
                        "type": "integer",
                        "title": "Record Limit",
                        "default": 100,
                        "description": "Maximum number of drug labels to fetch per sync",
                    },
                },
            },
        }


# Required entry point for Airbyte CDK
def source() -> SourceOpenFDA:
    """Return the source instance"""
    return SourceOpenFDA()
