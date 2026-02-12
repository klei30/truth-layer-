"""
Database Models with pgvector support
Based on Context7 pgvector-python documentation
"""

import uuid
from sqlalchemy import String, Integer, Text, DateTime, Float, JSON, Index, text, Uuid
from sqlalchemy.orm import DeclarativeBase, Mapped, mapped_column
from pgvector.sqlalchemy import Vector
from datetime import datetime
from config import settings


class Base(DeclarativeBase):
    """Base class for all models"""

    pass


class Fact(Base):
    """
    Authoritative facts from FDA data with vector embeddings.
    Used for semantic retrieval during claim verification.
    """

    __tablename__ = "facts"

    id: Mapped[int] = mapped_column(Integer, primary_key=True)
    fact_id: Mapped[str] = mapped_column(String(100), unique=True, index=True)
    statement: Mapped[str] = mapped_column(Text, nullable=False)
    source: Mapped[str] = mapped_column(
        String(200), nullable=False
    )  # e.g., "openFDA/drug/label"
    source_version: Mapped[str] = mapped_column(
        String(50), nullable=False
    )  # e.g., "2024-01-18"
    drug_name: Mapped[str] = mapped_column(String(200), nullable=True, index=True)
    category: Mapped[str] = mapped_column(
        String(50), index=True
    )  # dosage, indication, contraindication, warning
    domain: Mapped[str] = mapped_column(
        String(50), default="pharma", index=True
    )  # pharma, finance, insurance, legal

    # Vector embedding (384 dimensions for all-MiniLM-L6-v2)
    embedding: Mapped[Vector] = mapped_column(Vector(settings.embedding_dimension))

    # Dosage calculation columns
    tablet_strength_mg: Mapped[float] = mapped_column(Float, nullable=True)
    tablet_count: Mapped[int] = mapped_column(Integer, nullable=True)
    max_daily_mg: Mapped[float] = mapped_column(Float, nullable=True)
    dose_context: Mapped[str] = mapped_column(String(50), nullable=True, default="prescription")
    calculation_source: Mapped[str] = mapped_column(String(50), nullable=True)

    created_at: Mapped[datetime] = mapped_column(
        DateTime, default=datetime.utcnow, nullable=False
    )
    updated_at: Mapped[datetime] = mapped_column(
        DateTime, default=datetime.utcnow, onupdate=datetime.utcnow
    )


class Certificate(Base):
    """
    Immutable certificates for verified claims.
    Includes cryptographic proof hash for verification.
    """

    __tablename__ = "certificates"

    id: Mapped[str] = mapped_column(
        String(100), primary_key=True
    )  # e.g., TL-PHARMA-20240118-ABC123
    claim_hash: Mapped[str] = mapped_column(
        String(64), index=True, nullable=False
    )  # SHA-256 of claim
    claim_text: Mapped[str] = mapped_column(Text, nullable=False)

    # Verification verdict
    verdict: Mapped[str] = mapped_column(
        String(50), nullable=False
    )  # certified, rejected, pending_review

    # Metrics
    entity_grounding: Mapped[float] = mapped_column(Float, nullable=True)
    relation_preservation: Mapped[float] = mapped_column(Float, nullable=True)
    confidence_score: Mapped[float] = mapped_column(Float, nullable=True)

    # Evidence and proof
    evidence: Mapped[dict] = mapped_column(JSON, nullable=True)  # List of fact IDs used
    proof_hash: Mapped[str] = mapped_column(
        String(64), unique=True, nullable=False
    )  # SHA-256 proof

    # Expert review (if applicable)
    expert_reviewed: Mapped[bool] = mapped_column(default=False)
    expert_verdict: Mapped[str] = mapped_column(String(50), nullable=True)
    expert_notes: Mapped[str] = mapped_column(Text, nullable=True)

    # Timestamps
    issued_at: Mapped[datetime] = mapped_column(
        DateTime, default=datetime.utcnow, nullable=False
    )
    expires_at: Mapped[datetime] = mapped_column(DateTime, nullable=False)

    # Insurance/Risk signals
    risk_level: Mapped[str] = mapped_column(
        String(20), nullable=True
    )  # low, medium, high
    domain: Mapped[str] = mapped_column(String(50), default="pharma", index=True)


class AuditLog(Base):
    """
    Immutable audit trail for all certification actions.
    Ensures full reproducibility and compliance.
    """

    __tablename__ = "audit_logs"

    id: Mapped[int] = mapped_column(Integer, primary_key=True)
    certificate_id: Mapped[str] = mapped_column(String(100), index=True, nullable=False)
    action: Mapped[str] = mapped_column(
        String(50), nullable=False
    )  # created, verified, reviewed, etc.
    actor: Mapped[str] = mapped_column(
        String(100), nullable=False
    )  # system, expert_id, etc.
    details: Mapped[dict] = mapped_column(JSON, nullable=True)
    timestamp: Mapped[datetime] = mapped_column(
        DateTime, default=datetime.utcnow, nullable=False, index=True
    )


class ExpertTask(Base):
    """
    Expert review tasks for claims requiring human verification.
    Integrates with Argilla for annotation workflow.
    """

    __tablename__ = "expert_tasks"

    id: Mapped[uuid.UUID] = mapped_column(Uuid, primary_key=True, default=uuid.uuid4)
    claim_text: Mapped[str] = mapped_column(Text, nullable=False)
    claim_hash: Mapped[str] = mapped_column(String(64), nullable=False)
    evidence: Mapped[dict] = mapped_column(JSON, nullable=False)
    entity_grounding: Mapped[float] = mapped_column(Float, nullable=False)
    relation_preservation: Mapped[float] = mapped_column(Float, nullable=False)
    confidence: Mapped[float] = mapped_column(Float, nullable=False)
    domain: Mapped[str] = mapped_column(String(50), nullable=False)
    priority: Mapped[str] = mapped_column(
        String(20), default="normal"
    )  # low, normal, high, urgent
    status: Mapped[str] = mapped_column(
        String(20), default="pending"
    )  # pending, assigned, completed, expired
    assigned_to: Mapped[str] = mapped_column(String(100), nullable=True)
    argilla_task_id: Mapped[str] = mapped_column(String(100), nullable=True)
    verdict: Mapped[str] = mapped_column(
        String(50), nullable=True
    )  # approved, rejected, needs_info
    expert_notes: Mapped[str] = mapped_column(Text, nullable=True)
    created_at: Mapped[datetime] = mapped_column(
        DateTime, default=datetime.utcnow, nullable=False
    )
    assigned_at: Mapped[datetime] = mapped_column(DateTime, nullable=True)
    completed_at: Mapped[datetime] = mapped_column(DateTime, nullable=True)
    deadline: Mapped[datetime] = mapped_column(DateTime, nullable=True)


# Define indexes for pgvector
# IVFFlat index for cosine distance (recommended for production with 10k+ vectors)
facts_ivfflat_index = Index(
    "facts_embedding_ivfflat_idx",
    Fact.embedding,
    postgresql_using="ivfflat",
    postgresql_with={"lists": 100},
    postgresql_ops={"embedding": "vector_cosine_ops"},
)

# Optional: HNSW index for better quality (more memory, slower inserts)
# facts_hnsw_index = Index(
#     'facts_embedding_hnsw_idx',
#     Fact.embedding,
#     postgresql_using='hnsw',
#     postgresql_with={'m': 16, 'ef_construction': 64},
#     postgresql_ops={'embedding': 'vector_l2_ops'}
# )
