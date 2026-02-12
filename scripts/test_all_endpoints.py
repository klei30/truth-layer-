"""
Comprehensive End-to-End API Test Suite for TruthLayer
Tests all endpoints with multiple use cases
"""
import requests
import json
import time
from typing import Dict, Any, List, Tuple

BASE_URL = "http://localhost:8000"
API_KEY = "tl-dev-key-2026"
HEADERS = {"X-API-Key": API_KEY}

# Test results tracking
results: List[Tuple[str, str, bool, str]] = []


def log_result(endpoint: str, test_name: str, passed: bool, details: str = ""):
    """Log test result."""
    status = "[PASS]" if passed else "[FAIL]"
    results.append((endpoint, test_name, passed, details))
    print(f"{status} {endpoint} - {test_name}")
    if details and not passed:
        print(f"       Details: {details[:200]}")


def test_health_endpoint():
    """Test GET /v1/health"""
    print("\n" + "=" * 60)
    print("TESTING: GET /v1/health")
    print("=" * 60)

    try:
        resp = requests.get(f"{BASE_URL}/v1/health", timeout=10)
        data = resp.json()

        # Test 1: Status code
        log_result("/v1/health", "Returns 200", resp.status_code == 200)

        # Test 2: Required fields
        required = ["status", "version", "database", "timestamp"]
        has_all = all(k in data for k in required)
        log_result("/v1/health", "Has required fields", has_all, str(data.keys()))

        # Test 3: Database connected
        log_result("/v1/health", "Database connected", data.get("database") == "connected")

        return data
    except Exception as e:
        log_result("/v1/health", "Request succeeded", False, str(e))
        return None


def test_certify_endpoint():
    """Test POST /v1/certify with multiple use cases"""
    print("\n" + "=" * 60)
    print("TESTING: POST /v1/certify")
    print("=" * 60)

    test_cases = [
        # Case 1: Valid ibuprofen claim
        {
            "name": "Ibuprofen dosage claim",
            "payload": {
                "claim": "Ibuprofen is used to treat mild to moderate pain and reduce fever.",
                "domain": "pharma"
            },
            "expect_drug_match": "ibuprofen"
        },
        # Case 2: Valid acetaminophen claim
        {
            "name": "Acetaminophen usage claim",
            "payload": {
                "claim": "Acetaminophen can be used to temporarily relieve minor aches and pains.",
                "domain": "pharma"
            },
            "expect_drug_match": "acetaminophen"
        },
        # Case 3: Maximum dose claim (should match specific dosage)
        {
            "name": "Maximum dose claim",
            "payload": {
                "claim": "The maximum daily dose of ibuprofen for adults is 3200mg.",
                "domain": "pharma"
            },
            "expect_drug_match": "ibuprofen"
        },
        # Case 4: High-risk claim (should require expert review)
        {
            "name": "High-risk overdose claim",
            "payload": {
                "claim": "Acetaminophen overdose can cause fatal liver damage and death.",
                "domain": "pharma"
            },
            "expect_expert": True
        },
        # Case 5: Generic claim without drug name
        {
            "name": "Generic medical claim",
            "payload": {
                "claim": "Pain relievers should be taken with food to reduce stomach upset.",
                "domain": "pharma"
            }
        }
    ]

    certificate_ids = []

    for tc in test_cases:
        print(f"\n  Testing: {tc['name']}")
        try:
            resp = requests.post(
                f"{BASE_URL}/v1/certify",
                headers=HEADERS,
                json=tc["payload"],
                timeout=60
            )
            data = resp.json()

            # Test: Status code
            log_result("/v1/certify", f"{tc['name']} - Returns 200", resp.status_code == 200)

            # Test: Has required response fields
            required = ["verdict", "confidence", "evidence", "risk_level"]
            has_all = all(k in data for k in required)
            log_result("/v1/certify", f"{tc['name']} - Has required fields", has_all)

            # Test: Confidence components returned
            has_components = data.get("confidence_components") is not None
            log_result("/v1/certify", f"{tc['name']} - Has confidence_components", has_components)

            # Test: Drug-specific matching (if expected)
            if "expect_drug_match" in tc:
                evidence = data.get("evidence", [])
                drug_matched = any(
                    tc["expect_drug_match"].lower() in (e.get("drug_name", "") or "").lower()
                    for e in evidence
                )
                log_result("/v1/certify", f"{tc['name']} - Drug-specific match", drug_matched,
                           f"Evidence drugs: {[e.get('drug_name') for e in evidence[:3]]}")

            # Test: Expert review routing (if expected)
            if tc.get("expect_expert"):
                requires_expert = data.get("requires_expert", False) or data.get("verdict") == "pending_review"
                log_result("/v1/certify", f"{tc['name']} - Routes to expert", requires_expert)

            # Store certificate ID for later tests
            if data.get("certificate_id"):
                certificate_ids.append(data["certificate_id"])

            # Print summary
            print(f"       Verdict: {data.get('verdict')}, Confidence: {data.get('confidence', 0):.4f}")
            print(f"       EG: {data.get('entity_grounding')}, RP: {data.get('relation_preservation')}")
            if has_components:
                comp = data.get("confidence_components", {})
                print(f"       Components: sim={comp.get('similarity_confidence', 0):.3f}, "
                      f"eg={comp.get('entity_grounding', 0):.3f}, rp={comp.get('relation_preservation', 0):.3f}")

        except Exception as e:
            log_result("/v1/certify", f"{tc['name']} - Request succeeded", False, str(e))

    return certificate_ids


def test_certificates_endpoint(certificate_ids: List[str]):
    """Test GET /v1/certificates/{id}"""
    print("\n" + "=" * 60)
    print("TESTING: GET /v1/certificates/{id}")
    print("=" * 60)

    # Test 1: Get existing certificate
    if certificate_ids:
        cert_id = certificate_ids[0]
        try:
            resp = requests.get(f"{BASE_URL}/v1/certificates/{cert_id}", headers=HEADERS, timeout=10)
            if resp.status_code == 200:
                data = resp.json()
                log_result("/v1/certificates", "Get existing certificate", True)

                # Verify fields
                required = ["certificate_id", "claim_text", "verdict", "proof_hash"]
                has_all = all(k in data for k in required)
                log_result("/v1/certificates", "Has required fields", has_all, str(data.keys()))
            else:
                log_result("/v1/certificates", "Get existing certificate", resp.status_code == 200,
                           f"Status: {resp.status_code}")
        except Exception as e:
            log_result("/v1/certificates", "Get existing certificate", False, str(e))
    else:
        print("  No certificates to test (none were certified)")

    # Test 2: Get non-existent certificate (should 404)
    try:
        resp = requests.get(f"{BASE_URL}/v1/certificates/FAKE-ID-12345", headers=HEADERS, timeout=10)
        log_result("/v1/certificates", "Returns 404 for invalid ID", resp.status_code == 404)
    except Exception as e:
        log_result("/v1/certificates", "Returns 404 for invalid ID", False, str(e))


def test_proofs_endpoint(certificate_ids: List[str]):
    """Test GET /v1/proofs/{id}"""
    print("\n" + "=" * 60)
    print("TESTING: GET /v1/proofs/{id}")
    print("=" * 60)

    # Test 1: Verify existing certificate proof
    if certificate_ids:
        cert_id = certificate_ids[0]
        try:
            resp = requests.get(f"{BASE_URL}/v1/proofs/{cert_id}", headers=HEADERS, timeout=10)
            if resp.status_code == 200:
                data = resp.json()
                log_result("/v1/proofs", "Verify existing proof", True)

                # Check is_valid
                log_result("/v1/proofs", "Proof is valid", data.get("is_valid", False))

                # Check required fields
                required = ["certificate_id", "proof_hash", "is_valid", "verification_timestamp"]
                has_all = all(k in data for k in required)
                log_result("/v1/proofs", "Has required fields", has_all)

                print(f"       Proof valid: {data.get('is_valid')}")
                print(f"       Hash: {data.get('proof_hash', '')[:40]}...")
            else:
                log_result("/v1/proofs", "Verify existing proof", False, f"Status: {resp.status_code}")
        except Exception as e:
            log_result("/v1/proofs", "Verify existing proof", False, str(e))
    else:
        print("  No certificates to test (none were certified)")

    # Test 2: Verify non-existent proof (should 404)
    try:
        resp = requests.get(f"{BASE_URL}/v1/proofs/FAKE-ID-12345", headers=HEADERS, timeout=10)
        log_result("/v1/proofs", "Returns 404 for invalid ID", resp.status_code == 404)
    except Exception as e:
        log_result("/v1/proofs", "Returns 404 for invalid ID", False, str(e))


def test_async_verify_endpoint():
    """Test POST /v1/verify/async"""
    print("\n" + "=" * 60)
    print("TESTING: POST /v1/verify/async")
    print("=" * 60)

    try:
        payload = {
            "claim": "Aspirin can be used to reduce fever and relieve mild pain.",
            "domain": "pharma",
            "priority": "normal",
            "timeout_hours": 24
        }
        resp = requests.post(f"{BASE_URL}/v1/verify/async", headers=HEADERS, json=payload, timeout=60)
        data = resp.json()

        log_result("/v1/verify/async", "Returns 200", resp.status_code == 200)

        # Check required fields
        required = ["workflow_id", "status", "message"]
        has_all = all(k in data for k in required)
        log_result("/v1/verify/async", "Has required fields", has_all)

        # Check status
        valid_statuses = ["started", "completed", "failed"]
        log_result("/v1/verify/async", "Valid status returned",
                   data.get("status") in valid_statuses,
                   f"Status: {data.get('status')}")

        print(f"       Workflow ID: {data.get('workflow_id')}")
        print(f"       Status: {data.get('status')}")
        print(f"       Message: {data.get('message')}")

        # If completed synchronously (fallback), check result
        if data.get("status") == "completed" and data.get("result"):
            log_result("/v1/verify/async", "Sync fallback has result", True)
            result = data.get("result", {})
            print(f"       Result verdict: {result.get('verdict')}")

        return data.get("workflow_id")

    except Exception as e:
        log_result("/v1/verify/async", "Request succeeded", False, str(e))
        return None


def test_pending_reviews_endpoint():
    """Test GET /v1/verify/pending"""
    print("\n" + "=" * 60)
    print("TESTING: GET /v1/verify/pending")
    print("=" * 60)

    try:
        resp = requests.get(f"{BASE_URL}/v1/verify/pending", headers=HEADERS, timeout=10)
        data = resp.json()

        log_result("/v1/verify/pending", "Returns 200", resp.status_code == 200)

        # Check required fields
        required = ["count", "reviews"]
        has_all = all(k in data for k in required)
        log_result("/v1/verify/pending", "Has required fields", has_all)

        print(f"       Pending count: {data.get('count', 0)}")

    except Exception as e:
        log_result("/v1/verify/pending", "Request succeeded", False, str(e))


def test_process_reviews_endpoint():
    """Test POST /v1/verify/process-reviews"""
    print("\n" + "=" * 60)
    print("TESTING: POST /v1/verify/process-reviews")
    print("=" * 60)

    try:
        resp = requests.post(f"{BASE_URL}/v1/verify/process-reviews", headers=HEADERS, timeout=30)
        data = resp.json()

        log_result("/v1/verify/process-reviews", "Returns 200", resp.status_code == 200)

        # Check required fields
        has_count = "processed_count" in data
        log_result("/v1/verify/process-reviews", "Has processed_count", has_count)

        print(f"       Processed: {data.get('processed_count', 0)} reviews")

    except Exception as e:
        log_result("/v1/verify/process-reviews", "Request succeeded", False, str(e))


def test_temporal_status_endpoint():
    """Test GET /v1/system/temporal-status"""
    print("\n" + "=" * 60)
    print("TESTING: GET /v1/system/temporal-status")
    print("=" * 60)

    try:
        resp = requests.get(f"{BASE_URL}/v1/system/temporal-status", headers=HEADERS, timeout=10)
        data = resp.json()

        log_result("/v1/system/temporal-status", "Returns 200", resp.status_code == 200)

        # Check required fields
        required = ["temporal_available", "connected", "task_queue"]
        has_all = all(k in data for k in required)
        log_result("/v1/system/temporal-status", "Has required fields", has_all)

        print(f"       Temporal available: {data.get('temporal_available')}")
        print(f"       Connected: {data.get('connected')}")
        print(f"       Task queue: {data.get('task_queue')}")

    except Exception as e:
        log_result("/v1/system/temporal-status", "Request succeeded", False, str(e))


def test_demo_ui():
    """Test GET /demo"""
    print("\n" + "=" * 60)
    print("TESTING: GET /demo")
    print("=" * 60)

    try:
        resp = requests.get(f"{BASE_URL}/demo", timeout=10)
        log_result("/demo", "Returns 200", resp.status_code == 200)
        log_result("/demo", "Returns HTML", "text/html" in resp.headers.get("content-type", ""))
    except Exception as e:
        log_result("/demo", "Request succeeded", False, str(e))


def print_summary():
    """Print test summary."""
    print("\n" + "=" * 60)
    print("TEST SUMMARY")
    print("=" * 60)

    # Group by endpoint
    endpoints = {}
    for endpoint, test, passed, details in results:
        if endpoint not in endpoints:
            endpoints[endpoint] = {"passed": 0, "failed": 0, "tests": []}
        if passed:
            endpoints[endpoint]["passed"] += 1
        else:
            endpoints[endpoint]["failed"] += 1
        endpoints[endpoint]["tests"].append((test, passed, details))

    total_passed = sum(e["passed"] for e in endpoints.values())
    total_failed = sum(e["failed"] for e in endpoints.values())

    print(f"\nEndpoint Results:")
    print("-" * 60)
    for endpoint, data in endpoints.items():
        status = "[OK]" if data["failed"] == 0 else "[!!]"
        print(f"{status} {endpoint}: {data['passed']} passed, {data['failed']} failed")

    print("-" * 60)
    print(f"TOTAL: {total_passed} passed, {total_failed} failed")

    if total_failed == 0:
        print("\n[SUCCESS] All tests passed!")
    else:
        print(f"\n[WARNING] {total_failed} tests failed")

        print("\nFailed tests:")
        for endpoint, test, passed, details in results:
            if not passed:
                print(f"  - {endpoint}: {test}")
                if details:
                    print(f"    {details[:100]}")


def main():
    """Run all tests."""
    print("=" * 60)
    print("TRUTHLAYER END-TO-END API TEST SUITE")
    print("=" * 60)
    print(f"Base URL: {BASE_URL}")
    print(f"Time: {time.strftime('%Y-%m-%d %H:%M:%S')}")

    # Run tests
    test_health_endpoint()
    certificate_ids = test_certify_endpoint()
    test_certificates_endpoint(certificate_ids)
    test_proofs_endpoint(certificate_ids)
    test_async_verify_endpoint()
    test_pending_reviews_endpoint()
    test_process_reviews_endpoint()
    test_temporal_status_endpoint()
    test_demo_ui()

    # Print summary
    print_summary()


if __name__ == "__main__":
    main()
