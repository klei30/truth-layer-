"""
TruthLayer Metrics Module
Prometheus metrics for monitoring and observability
"""
from core.metrics.prometheus_metrics import (
    # Counters
    CERTIFICATIONS_TOTAL,
    CERTIFICATION_ERRORS,
    EXPERT_REVIEWS_SUBMITTED,
    EXPERT_REVIEWS_COMPLETED,
    EVIDENCE_SEARCHES,
    # Histograms
    CERTIFICATION_LATENCY,
    EVIDENCE_RETRIEVAL_LATENCY,
    ENTITY_GROUNDING_LATENCY,
    RELATION_PRESERVATION_LATENCY,
    # Gauges
    PENDING_REVIEWS,
    FACTS_IN_DATABASE,
    ACTIVE_WORKFLOWS,
    CACHE_SIZE,
    AVERAGE_CONFIDENCE,
    AVERAGE_ENTITY_GROUNDING,
    AVERAGE_RELATION_PRESERVATION,
    # Info
    TRUTHLAYER_INFO,
    # Helper functions
    record_certification,
    record_certification_error,
    record_evidence_search,
    record_expert_review_submitted,
    record_expert_review_completed,
    update_pending_reviews,
    update_facts_count,
    set_application_info,
    time_operation,
    # Setup
    setup_prometheus_instrumentator,
)

__all__ = [
    "CERTIFICATIONS_TOTAL",
    "CERTIFICATION_ERRORS",
    "EXPERT_REVIEWS_SUBMITTED",
    "EXPERT_REVIEWS_COMPLETED",
    "EVIDENCE_SEARCHES",
    "CERTIFICATION_LATENCY",
    "EVIDENCE_RETRIEVAL_LATENCY",
    "ENTITY_GROUNDING_LATENCY",
    "RELATION_PRESERVATION_LATENCY",
    "PENDING_REVIEWS",
    "FACTS_IN_DATABASE",
    "ACTIVE_WORKFLOWS",
    "CACHE_SIZE",
    "AVERAGE_CONFIDENCE",
    "AVERAGE_ENTITY_GROUNDING",
    "AVERAGE_RELATION_PRESERVATION",
    "TRUTHLAYER_INFO",
    "record_certification",
    "record_certification_error",
    "record_evidence_search",
    "record_expert_review_submitted",
    "record_expert_review_completed",
    "update_pending_reviews",
    "update_facts_count",
    "set_application_info",
    "time_operation",
    "setup_prometheus_instrumentator",
]
