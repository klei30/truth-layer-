"""
TruthLayer Configuration Settings
Uses Pydantic Settings for environment variable management
"""

from pydantic_settings import BaseSettings, SettingsConfigDict
from typing import Optional


class Settings(BaseSettings):
    """Application settings loaded from environment variables"""

    model_config = SettingsConfigDict(
        env_file=".env", env_file_encoding="utf-8", case_sensitive=False
    )

    # Database (asyncpg driver required for async SQLAlchemy)
    database_url: str = (
        "postgresql+asyncpg://truthlayer:truthlayer_dev_2024@localhost:5432/truthlayer"
    )
    database_pool_size: int = 20
    database_max_overflow: int = 10

    # Redis
    redis_url: str = "redis://localhost:6379/0"

    # API
    api_title: str = "TruthLayer API"
    api_version: str = "1.0.0"
    api_host: str = "0.0.0.0"
    api_port: int = 8000

    # Security
    secret_key: str = "dev-secret-key-change-in-production"
    api_key: str = "truthlayer_dev_key_2024"
    require_api_key: bool = True  # API key required for protected endpoints

    # Rate Limiting
    rate_limit_per_minute: int = 60

    # Certification Thresholds (Enhanced for hallucination detection)
    # Raised thresholds to prevent false positives and hallucination certification
    entity_grounding_threshold: float = 0.90  # Entities must strongly match evidence
    relation_preservation_threshold: float = 0.80  # Relations must be well-preserved
    confidence_threshold: float = 0.80  # Overall confidence threshold

    # Certificate Settings
    certificate_validity_days: int = 365

    # FDA API
    fda_api_base_url: str = "https://api.fda.gov"
    fda_api_rate_limit: int = 240

    # Embedding Model
    embedding_model: str = "all-MiniLM-L6-v2"
    embedding_dimension: int = 384

    # Logging
    log_level: str = "INFO"

    # Argilla (Expert Review UI)
    argilla_api_url: str = "http://localhost:6900"
    argilla_api_key: str = "owner.apikey"
    argilla_workspace: str = "truthlayer"

    # Temporal (Async Workflows)
    temporal_host: str = "localhost:7233"
    temporal_namespace: str = "default"
    temporal_task_queue: str = "truthlayer-verification"

    # Neo4j (Knowledge Graph for exact matching)
    neo4j_uri: str = "bolt://localhost:7687"
    neo4j_username: str = "neo4j"
    neo4j_password: str = "truthlayer_neo4j_2024"
    neo4j_database: str = "neo4j"

    # Qdrant (Vector Database for semantic fallback)
    qdrant_url: str = "http://localhost:6333"
    qdrant_collection: str = "pharma_facts"


# Global settings instance
settings = Settings()
