"""
TruthLayer Prometheus Metrics
Custom metrics for monitoring certification performance and system health
"""
from prometheus_client import Counter, Histogram, Gauge, Info
from prometheus_fastapi_instrumentator import Instrumentator, metrics
from prometheus_fastapi_instrumentator.metrics import Info as MetricInfo
from fastapi import FastAPI
from functools import wraps
from typing import Callable
import time

# ============================================================================
# Custom Counters
# ============================================================================

# Certification metrics
CERTIFICATIONS_TOTAL = Counter(
    "truthlayer_certifications_total",
    "Total number of certification requests",
    ["domain", "verdict"]
)

CERTIFICATION_ERRORS = Counter(
    "truthlayer_certification_errors_total",
    "Total number of certification errors",
    ["domain", "error_type"]
)

# Expert review metrics
EXPERT_REVIEWS_SUBMITTED = Counter(
    "truthlayer_expert_reviews_submitted_total",
    "Total claims submitted for expert review",
    ["domain", "risk_level"]
)

EXPERT_REVIEWS_COMPLETED = Counter(
    "truthlayer_expert_reviews_completed_total",
    "Total expert reviews completed",
    ["domain", "verdict"]
)

# Evidence retrieval metrics
EVIDENCE_SEARCHES = Counter(
    "truthlayer_evidence_searches_total",
    "Total evidence search operations",
    ["domain", "cache_hit"]
)

# ============================================================================
# Custom Histograms
# ============================================================================

CERTIFICATION_LATENCY = Histogram(
    "truthlayer_certification_duration_seconds",
    "Time spent processing certification requests",
    ["domain"],
    buckets=(0.1, 0.5, 1.0, 2.0, 5.0, 10.0, 30.0, 60.0)
)

EVIDENCE_RETRIEVAL_LATENCY = Histogram(
    "truthlayer_evidence_retrieval_duration_seconds",
    "Time spent retrieving evidence",
    ["domain"],
    buckets=(0.01, 0.05, 0.1, 0.25, 0.5, 1.0, 2.0, 5.0)
)

ENTITY_GROUNDING_LATENCY = Histogram(
    "truthlayer_entity_grounding_duration_seconds",
    "Time spent computing entity grounding scores",
    buckets=(0.01, 0.05, 0.1, 0.25, 0.5, 1.0)
)

RELATION_PRESERVATION_LATENCY = Histogram(
    "truthlayer_relation_preservation_duration_seconds",
    "Time spent computing relation preservation scores",
    buckets=(0.01, 0.05, 0.1, 0.25, 0.5, 1.0)
)

# ============================================================================
# Custom Gauges
# ============================================================================

PENDING_REVIEWS = Gauge(
    "truthlayer_pending_reviews",
    "Number of claims pending expert review",
    ["domain"]
)

FACTS_IN_DATABASE = Gauge(
    "truthlayer_facts_total",
    "Total number of facts in the database",
    ["domain"]
)

ACTIVE_WORKFLOWS = Gauge(
    "truthlayer_active_temporal_workflows",
    "Number of active Temporal verification workflows"
)

CACHE_SIZE = Gauge(
    "truthlayer_cache_entries",
    "Number of entries in Redis cache"
)

# Score distribution gauges
AVERAGE_CONFIDENCE = Gauge(
    "truthlayer_average_confidence_score",
    "Rolling average of confidence scores",
    ["domain"]
)

AVERAGE_ENTITY_GROUNDING = Gauge(
    "truthlayer_average_entity_grounding",
    "Rolling average of entity grounding scores",
    ["domain"]
)

AVERAGE_RELATION_PRESERVATION = Gauge(
    "truthlayer_average_relation_preservation",
    "Rolling average of relation preservation scores",
    ["domain"]
)

# ============================================================================
# System Info
# ============================================================================

TRUTHLAYER_INFO = Info(
    "truthlayer",
    "TruthLayer application information"
)


# ============================================================================
# Helper Functions
# ============================================================================

def record_certification(domain: str, verdict: str, duration: float,
                        confidence: float, entity_grounding: float,
                        relation_preservation: float):
    """Record metrics for a completed certification."""
    CERTIFICATIONS_TOTAL.labels(domain=domain, verdict=verdict).inc()
    CERTIFICATION_LATENCY.labels(domain=domain).observe(duration)

    # Update rolling averages (simple last-value approach)
    AVERAGE_CONFIDENCE.labels(domain=domain).set(confidence)
    AVERAGE_ENTITY_GROUNDING.labels(domain=domain).set(entity_grounding)
    AVERAGE_RELATION_PRESERVATION.labels(domain=domain).set(relation_preservation)


def record_certification_error(domain: str, error_type: str):
    """Record a certification error."""
    CERTIFICATION_ERRORS.labels(domain=domain, error_type=error_type).inc()


def record_evidence_search(domain: str, cache_hit: bool, duration: float):
    """Record evidence search metrics."""
    EVIDENCE_SEARCHES.labels(domain=domain, cache_hit=str(cache_hit).lower()).inc()
    EVIDENCE_RETRIEVAL_LATENCY.labels(domain=domain).observe(duration)


def record_expert_review_submitted(domain: str, risk_level: str):
    """Record when a claim is submitted for expert review."""
    EXPERT_REVIEWS_SUBMITTED.labels(domain=domain, risk_level=risk_level).inc()


def record_expert_review_completed(domain: str, verdict: str):
    """Record when an expert review is completed."""
    EXPERT_REVIEWS_COMPLETED.labels(domain=domain, verdict=verdict).inc()


def update_pending_reviews(domain: str, count: int):
    """Update the pending reviews gauge."""
    PENDING_REVIEWS.labels(domain=domain).set(count)


def update_facts_count(domain: str, count: int):
    """Update the facts count gauge."""
    FACTS_IN_DATABASE.labels(domain=domain).set(count)


def set_application_info(version: str, environment: str):
    """Set application info labels."""
    TRUTHLAYER_INFO.info({
        "version": version,
        "environment": environment,
        "service": "truthlayer-api"
    })


# ============================================================================
# Timing Decorator
# ============================================================================

def time_operation(histogram: Histogram, labels: dict = None):
    """Decorator to time an operation and record to a histogram."""
    def decorator(func: Callable):
        @wraps(func)
        async def async_wrapper(*args, **kwargs):
            start = time.perf_counter()
            try:
                result = await func(*args, **kwargs)
                return result
            finally:
                duration = time.perf_counter() - start
                if labels:
                    histogram.labels(**labels).observe(duration)
                else:
                    histogram.observe(duration)

        @wraps(func)
        def sync_wrapper(*args, **kwargs):
            start = time.perf_counter()
            try:
                result = func(*args, **kwargs)
                return result
            finally:
                duration = time.perf_counter() - start
                if labels:
                    histogram.labels(**labels).observe(duration)
                else:
                    histogram.observe(duration)

        if asyncio_iscoroutinefunction(func):
            return async_wrapper
        return sync_wrapper
    return decorator


def asyncio_iscoroutinefunction(func):
    """Check if function is async."""
    import asyncio
    return asyncio.iscoroutinefunction(func)


# ============================================================================
# Instrumentator Setup
# ============================================================================

def setup_prometheus_instrumentator(app: FastAPI) -> Instrumentator:
    """
    Setup Prometheus instrumentation for the FastAPI app.

    This adds:
    - Default HTTP request metrics (latency, count, size)
    - Custom TruthLayer business metrics
    """
    instrumentator = Instrumentator(
        should_group_status_codes=True,
        should_ignore_untemplated=True,
        should_respect_env_var=True,
        should_instrument_requests_inprogress=True,
        excluded_handlers=["/metrics", "/health", "/v1/health"],
        inprogress_name="truthlayer_http_requests_inprogress",
        inprogress_labels=True,
    )

    # Add default metrics
    instrumentator.add(
        metrics.default(
            metric_namespace="truthlayer",
            metric_subsystem="http",
            latency_lowr_buckets=[0.01, 0.05, 0.1],
            latency_highr_buckets=[0.5, 1.0, 2.0, 5.0, 10.0, 30.0],
        )
    )

    # Add request size metric
    instrumentator.add(
        metrics.request_size(
            metric_namespace="truthlayer",
            metric_subsystem="http",
        )
    )

    # Add response size metric
    instrumentator.add(
        metrics.response_size(
            metric_namespace="truthlayer",
            metric_subsystem="http",
        )
    )

    # Add requests in progress metric
    instrumentator.add(
        metrics.requests(
            metric_namespace="truthlayer",
            metric_subsystem="http",
        )
    )

    return instrumentator
