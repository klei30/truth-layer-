"""
Comprehensive Status Check for TruthLayer
Tests all components and reports implementation status
"""
import requests
import json

BASE_URL = "http://localhost:8000"

def check(name, condition, details=""):
    status = "WORKING" if condition else "BROKEN"
    symbol = "[OK]" if condition else "[X]"
    print(f"  {symbol} {name}: {status}")
    if details:
        print(f"      {details}")
    return condition

def test_endpoints():
    """Test all API endpoints"""
    print("\n" + "=" * 70)
    print("API ENDPOINTS STATUS")
    print("=" * 70)

    results = {}

    # Health
    try:
        r = requests.get(f"{BASE_URL}/v1/health", timeout=5)
        results["health"] = check("GET /v1/health", r.status_code == 200, r.json().get("status"))
    except Exception as e:
        results["health"] = check("GET /v1/health", False, str(e))

    # Certify
    try:
        r = requests.post(f"{BASE_URL}/v1/certify", json={
            "claim": "Ibuprofen is used to reduce fever.",
            "domain": "pharma"
        }, timeout=60)
        data = r.json()
        results["certify"] = check("POST /v1/certify", r.status_code == 200,
            f"verdict={data.get('verdict')}, conf={data.get('confidence', 0):.2f}")
        cert_id = data.get("certificate_id")
    except Exception as e:
        results["certify"] = check("POST /v1/certify", False, str(e))
        cert_id = None

    # Get Certificate
    if cert_id:
        try:
            r = requests.get(f"{BASE_URL}/v1/certificates/{cert_id}", timeout=10)
            results["get_cert"] = check("GET /v1/certificates/{id}", r.status_code == 200)
        except Exception as e:
            results["get_cert"] = check("GET /v1/certificates/{id}", False, str(e))
    else:
        results["get_cert"] = check("GET /v1/certificates/{id}", False, "No cert to test")

    # Verify Proof
    if cert_id:
        try:
            r = requests.get(f"{BASE_URL}/v1/proofs/{cert_id}", timeout=10)
            data = r.json()
            results["proofs"] = check("GET /v1/proofs/{id}", r.status_code == 200,
                f"valid={data.get('is_valid')}")
        except Exception as e:
            results["proofs"] = check("GET /v1/proofs/{id}", False, str(e))
    else:
        results["proofs"] = check("GET /v1/proofs/{id}", False, "No cert to test")

    # Async Verify
    try:
        r = requests.post(f"{BASE_URL}/v1/verify/async", json={
            "claim": "Aspirin is a blood thinner.",
            "domain": "pharma"
        }, timeout=60)
        data = r.json()
        results["async"] = check("POST /v1/verify/async", r.status_code == 200,
            f"status={data.get('status')}")
    except Exception as e:
        results["async"] = check("POST /v1/verify/async", False, str(e))

    # Pending Reviews
    try:
        r = requests.get(f"{BASE_URL}/v1/verify/pending", timeout=10)
        data = r.json()
        results["pending"] = check("GET /v1/verify/pending", r.status_code == 200,
            f"count={data.get('count')}")
    except Exception as e:
        results["pending"] = check("GET /v1/verify/pending", False, str(e))

    # Audit Logs
    try:
        r = requests.get(f"{BASE_URL}/v1/audit/logs", timeout=10)
        data = r.json()
        results["audit_logs"] = check("GET /v1/audit/logs", r.status_code == 200,
            f"total={data.get('total')}")
    except Exception as e:
        results["audit_logs"] = check("GET /v1/audit/logs", False, str(e))

    # Audit Stats
    try:
        r = requests.get(f"{BASE_URL}/v1/audit/stats", timeout=10)
        data = r.json()
        results["audit_stats"] = check("GET /v1/audit/stats", r.status_code == 200,
            f"certs={data.get('total_certificates')}")
    except Exception as e:
        results["audit_stats"] = check("GET /v1/audit/stats", False, str(e))

    # Temporal Status
    try:
        r = requests.get(f"{BASE_URL}/v1/system/temporal-status", timeout=10)
        data = r.json()
        results["temporal"] = check("GET /v1/system/temporal-status", r.status_code == 200,
            f"connected={data.get('connected')}")
    except Exception as e:
        results["temporal"] = check("GET /v1/system/temporal-status", False, str(e))

    # Demo UI
    try:
        r = requests.get(f"{BASE_URL}/demo", timeout=10)
        results["demo"] = check("GET /demo", r.status_code == 200 and "html" in r.headers.get("content-type", ""))
    except Exception as e:
        results["demo"] = check("GET /demo", False, str(e))

    return results


def test_services():
    """Test external services"""
    print("\n" + "=" * 70)
    print("EXTERNAL SERVICES STATUS")
    print("=" * 70)

    results = {}

    # Elasticsearch
    try:
        r = requests.get("http://localhost:9200", timeout=5)
        results["elasticsearch"] = check("Elasticsearch", r.status_code == 200, "Port 9200")
    except:
        results["elasticsearch"] = check("Elasticsearch", False, "Not reachable")

    # Temporal
    try:
        r = requests.get("http://localhost:8088", timeout=5)
        results["temporal_ui"] = check("Temporal UI", r.status_code == 200, "Port 8088")
    except:
        results["temporal_ui"] = check("Temporal UI", False, "Not reachable")

    # Argilla
    try:
        r = requests.get("http://localhost:6900", timeout=5)
        results["argilla"] = check("Argilla", r.status_code == 200, "Port 6900")
    except:
        results["argilla"] = check("Argilla", False, "Not reachable")

    # Redis
    try:
        import redis
        r = redis.Redis(host='localhost', port=6379)
        r.ping()
        results["redis"] = check("Redis", True, "Port 6379")
    except:
        results["redis"] = check("Redis", False, "Not reachable")

    return results


def test_core_features():
    """Test core ML/verification features"""
    print("\n" + "=" * 70)
    print("CORE FEATURES STATUS")
    print("=" * 70)

    # Drug-specific search
    try:
        r = requests.post(f"{BASE_URL}/v1/certify", json={
            "claim": "Ibuprofen maximum daily dose is 3200mg.",
            "domain": "pharma"
        }, timeout=60)
        data = r.json()
        evidence = data.get("evidence", [])
        drug_match = any("ibuprofen" in (e.get("drug_name", "") or "").lower() for e in evidence)
        check("Drug-specific search", drug_match,
            f"Found {len(evidence)} evidence items, drug matched: {drug_match}")
    except Exception as e:
        check("Drug-specific search", False, str(e))

    # Entity Grounding
    try:
        eg = data.get("entity_grounding")
        check("Entity Grounding (HalluGraph)", eg is not None and eg > 0, f"EG={eg}")
    except:
        check("Entity Grounding (HalluGraph)", False, "Not available")

    # Relation Preservation
    try:
        rp = data.get("relation_preservation")
        check("Relation Preservation (HalluGraph)", rp is not None, f"RP={rp}")
    except:
        check("Relation Preservation (HalluGraph)", False, "Not available")

    # Confidence Components
    try:
        cc = data.get("confidence_components")
        check("Confidence Components", cc is not None,
            f"Keys: {list(cc.keys()) if cc else 'None'}")
    except:
        check("Confidence Components", False, "Not available")

    # Auto-certification
    try:
        verdict = data.get("verdict")
        check("Auto-certification", verdict in ["certified", "pending_review", "rejected"],
            f"verdict={verdict}")
    except:
        check("Auto-certification", False, "Not available")


def main():
    print("=" * 70)
    print("TRUTHLAYER COMPREHENSIVE STATUS CHECK")
    print("=" * 70)

    test_endpoints()
    test_services()
    test_core_features()

    print("\n" + "=" * 70)
    print("CHECK COMPLETE")
    print("=" * 70)


if __name__ == "__main__":
    main()
