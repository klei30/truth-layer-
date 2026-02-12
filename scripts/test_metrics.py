"""Test Prometheus metrics module."""
import sys
sys.path.insert(0, ".")

try:
    from core.metrics import (
        setup_prometheus_instrumentator,
        CERTIFICATIONS_TOTAL,
        CERTIFICATION_LATENCY,
        record_certification,
        set_application_info
    )
    print("[OK] Prometheus metrics module loaded successfully")

    # Test recording a metric
    record_certification(
        domain="pharma",
        verdict="certified",
        duration=1.5,
        confidence=0.85,
        entity_grounding=0.9,
        relation_preservation=0.8
    )
    print("[OK] Recorded test certification metric")

    # Set app info
    set_application_info("1.0.0", "test")
    print("[OK] Set application info")

    print("\nAll Prometheus metrics tests passed!")

except ImportError as e:
    print(f"[FAIL] Import error: {e}")
    print("\nTry installing: pip install prometheus-fastapi-instrumentator prometheus-client")
except Exception as e:
    print(f"[FAIL] Error: {e}")
    import traceback
    traceback.print_exc()
