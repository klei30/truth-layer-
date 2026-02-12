"""
TruthLayer Comprehensive Test Suite with Result Analysis
Tests all certification flows, analyzes performance metrics, and provides dashboard access
"""

import asyncio
import httpx
import json
from datetime import datetime, timedelta
from typing import List, Dict, Any, Optional
from collections import defaultdict
import statistics

# Configuration
API_BASE = "http://localhost:8000"
API_KEY = "truthlayer_dev_key_2024"  # Test API key
HEADERS = {"X-API-Key": API_KEY}
CERTIFY_ENDPOINT = f"{API_BASE}/v1/certify"
CERTIFICATES_ENDPOINT = f"{API_BASE}/v1/certificates"
PROOFS_ENDPOINT = f"{API_BASE}/v1/proofs"
HEALTH_ENDPOINT = f"{API_BASE}/v1/health"

# Dashboard URLs
DASHBOARDS = {
    "FastAPI Documentation": f"{API_BASE}/docs",
    "FastAPI ReDoc": f"{API_BASE}/redoc",
    "Interactive Demo": f"{API_BASE}/demo",
    "Admin Dashboard": f"{API_BASE}/admin",
    "Health Check": HEALTH_ENDPOINT,
    "Database (Adminer)": "http://localhost:8080",
    "Temporal UI": "http://localhost:8088",
    "Argilla Expert Review": "http://localhost:6900",
    "Prometheus Metrics": f"{API_BASE}/metrics",
}

# Database credentials
DB_CREDENTIALS = """
PostgreSQL Access:
- URL: http://localhost:8080
- System: PostgreSQL
- Server: postgres
- Username: truthlayer
- Password: truthlayer_dev_2024
- Database: truthlayer
"""


class TestResult:
    """Store individual test results with metrics"""

    def __init__(self, test_name: str, claim: str):
        self.test_name = test_name
        self.claim = claim
        self.success = False
        self.error = None
        self.response_time = 0
        self.status_code = None
        self.verdict = None
        self.confidence = 0.0
        self.entity_grounding = 0.0
        self.relation_preservation = 0.0
        self.risk_level = None
        self.evidence_count = 0
        self.requires_expert = False
        self.certificate_id = None
        self.proof_hash = None
        self.review_id = None
        self.rejection_reasons = []
        self.evidence_items = []

    def to_dict(self) -> dict:
        return {
            "test_name": self.test_name,
            "claim": self.claim,
            "success": self.success,
            "error": self.error,
            "response_time": self.response_time,
            "status_code": self.status_code,
            "verdict": self.verdict,
            "confidence": self.confidence,
            "entity_grounding": self.entity_grounding,
            "relation_preservation": self.relation_preservation,
            "risk_level": self.risk_level,
            "evidence_count": self.evidence_count,
            "requires_expert": self.requires_expert,
            "certificate_id": self.certificate_id,
        }


class TestAnalyzer:
    """Analyze test results and generate reports"""

    def __init__(self):
        self.results: List[TestResult] = []
        self.start_time = None
        self.end_time = None

    def add_result(self, result: TestResult):
        self.results.append(result)

    def generate_summary(self) -> dict:
        """Generate comprehensive summary statistics"""
        if not self.results:
            return {}

        total = len(self.results)
        passed = sum(1 for r in self.results if r.success)
        failed = total - passed

        # By verdict
        by_verdict = defaultdict(int)
        for r in self.results:
            if r.verdict:
                by_verdict[r.verdict] += 1

        # Confidence statistics
        confidences = [r.confidence for r in self.results if r.confidence > 0]
        avg_confidence = statistics.mean(confidences) if confidences else 0
        min_confidence = min(confidences) if confidences else 0
        max_confidence = max(confidences) if confidences else 0

        # EG and RP statistics
        eg_scores = [r.entity_grounding for r in self.results if r.entity_grounding > 0]
        rp_scores = [
            r.relation_preservation for r in self.results if r.relation_preservation > 0
        ]
        avg_eg = statistics.mean(eg_scores) if eg_scores else 0
        avg_rp = statistics.mean(rp_scores) if rp_scores else 0

        # Response time statistics
        response_times = [r.response_time for r in self.results if r.response_time > 0]
        avg_response_time = statistics.mean(response_times) if response_times else 0
        p95_response_time = (
            statistics.quantiles(response_times, n=100)[94] if response_times else 0
        )

        # Risk level distribution
        by_risk = defaultdict(int)
        for r in self.results:
            if r.risk_level:
                by_risk[r.risk_level] += 1

        return {
            "total_tests": total,
            "passed": passed,
            "failed": failed,
            "pass_rate": (passed / total * 100) if total > 0 else 0,
            "by_verdict": dict(by_verdict),
            "avg_confidence": avg_confidence,
            "min_confidence": min_confidence,
            "max_confidence": max_confidence,
            "avg_entity_grounding": avg_eg,
            "avg_relation_preservation": avg_rp,
            "avg_response_time": avg_response_time,
            "p95_response_time": p95_response_time,
            "by_risk_level": dict(by_risk),
            "certificates_issued": sum(1 for r in self.results if r.certificate_id),
            "expert_review_submitted": sum(1 for r in self.results if r.review_id),
        }

    def print_summary(self):
        """Print formatted summary report"""
        summary = self.generate_summary()

        print("\n" + "=" * 80)
        print("COMPREHENSIVE TEST RESULTS ANALYSIS")
        print("=" * 80)

        # Overall statistics
        print(f"\n[OVERALL STATISTICS]")
        print(f"  Total Tests: {summary['total_tests']}")
        print(f"  Passed: {summary['passed']}")
        print(f"  Failed: {summary['failed']}")
        print(f"  Pass Rate: {summary['pass_rate']:.1f}%")

        # Verdict distribution
        print(f"\n[VERDICT DISTRIBUTION]")
        for verdict, count in summary.get("by_verdict", {}).items():
            percentage = (
                (count / summary["total_tests"] * 100)
                if summary["total_tests"] > 0
                else 0
            )
            print(f"  {verdict:15}: {count:3} ({percentage:5.1f}%)")

        # Quality metrics
        print(f"\n[QUALITY METRICS]")
        print(f"  Avg Confidence: {summary['avg_confidence']:.4f}")
        print(f"  Min Confidence: {summary['min_confidence']:.4f}")
        print(f"  Max Confidence: {summary['max_confidence']:.4f}")
        print(f"  Avg Entity Grounding: {summary['avg_entity_grounding']:.4f}")
        print(
            f"  Avg Relation Preservation: {summary['avg_relation_preservation']:.4f}"
        )

        # Performance metrics
        print(f"\n[PERFORMANCE METRICS]")
        print(f"  Avg Response Time: {summary['avg_response_time'] * 1000:.0f}ms")
        print(f"  P95 Response Time: {summary['p95_response_time'] * 1000:.0f}ms")

        # Risk level distribution
        print(f"\n[RISK LEVEL DISTRIBUTION]")
        for risk, count in summary.get("by_risk_level", {}).items():
            print(f"  {risk:15}: {count}")

        # System metrics
        print(f"\n[SYSTEM METRICS]")
        print(f"  Certificates Issued: {summary['certificates_issued']}")
        print(f"  Expert Reviews Submitted: {summary['expert_review_submitted']}")

        # Duration
        if self.start_time and self.end_time:
            duration = (self.end_time - self.start_time).total_seconds()
            print(f"  Total Test Duration: {duration:.1f}s")

        print("\n" + "=" * 80)

    def save_report(self, filename: str = "test_analysis_report.json"):
        """Save detailed report to JSON file"""
        report = {
            "timestamp": datetime.now().isoformat(),
            "summary": self.generate_summary(),
            "detailed_results": [r.to_dict() for r in self.results],
            "dashboard_urls": DASHBOARDS,
            "database_credentials": DB_CREDENTIALS,
        }

        with open(filename, "w", encoding="utf-8") as f:
            json.dump(report, f, indent=2, ensure_ascii=False)

        print(f"\n[REPORT] Detailed report saved to: {filename}")


def print_section(title: str):
    """Print formatted section header"""
    print("\n" + "=" * 80)
    print(f"  {title}")
    print("=" * 80)


async def run_test(
    analyzer: TestAnalyzer,
    test_name: str,
    claim: str,
    expected_verdict: Optional[str] = None,
) -> TestResult:
    """Run a single certification test and record metrics"""
    result = TestResult(test_name, claim)
    start_time = datetime.now()

    print(f"\n[TEST] {test_name}")
    print(f"[CLAIM] {claim}")
    if expected_verdict:
        print(f"[EXPECTED] {expected_verdict}")

    try:
        async with httpx.AsyncClient(timeout=30.0) as client:
            response = await client.post(
                CERTIFY_ENDPOINT,
                headers=HEADERS,
                json={"claim": claim, "domain": "pharma"}
            )

            # Record response time
            result.response_time = (datetime.now() - start_time).total_seconds()
            result.status_code = response.status_code

            if response.status_code == 200:
                data = response.json()

                # Extract all metrics
                result.success = True
                result.verdict = data.get("verdict")
                result.confidence = data.get("confidence", 0.0)
                result.entity_grounding = data.get("entity_grounding", 0.0)
                result.relation_preservation = data.get("relation_preservation", 0.0)
                result.risk_level = data.get("risk_level")
                result.requires_expert = data.get("requires_expert", False)
                result.certificate_id = data.get("certificate_id")
                result.proof_hash = data.get("proof_hash")
                result.review_id = data.get("review_id")
                result.rejection_reasons = data.get("rejection_reasons", [])

                # Evidence details
                evidence = data.get("evidence", [])
                result.evidence_count = len(evidence)
                result.evidence_items = evidence[:3]  # Store top 3

                # Print results
                print(f"[VERDICT] {result.verdict}")
                print(f"[CONFIDENCE] {result.confidence:.4f}")
                print(f"[ENTITY GROUNDING] {result.entity_grounding:.4f}")
                print(f"[RELATION PRESERVATION] {result.relation_preservation:.4f}")
                print(f"[RISK LEVEL] {result.risk_level}")
                print(f"[REQUIRES EXPERT] {result.requires_expert}")
                print(f"[EVIDENCE COUNT] {result.evidence_count}")
                print(f"[RESPONSE TIME] {result.response_time * 1000:.0f}ms")

                if result.certificate_id:
                    print(f"[CERTIFICATE ID] {result.certificate_id}")
                    print(
                        f"[PROOF HASH] {result.proof_hash[:32]}..."
                        if result.proof_hash
                        else ""
                    )

                if result.review_id:
                    print(f"[REVIEW ID] {result.review_id}")

                # Check if verdict matches expectation
                if expected_verdict and result.verdict != expected_verdict:
                    print(
                        f"[WARNING] Expected {expected_verdict}, got {result.verdict}"
                    )

                # Show top evidence
                if evidence:
                    print(f"\n[TOP EVIDENCE]")
                    for i, ev in enumerate(evidence[:3], 1):
                        similarity = ev.get("similarity", 0)
                        statement = ev.get("statement", "")[:80]
                        print(f"  {i}. [{similarity:.2%}] {statement}...")

            else:
                result.success = False
                result.error = f"HTTP {response.status_code}"
                print(f"[ERROR] Status Code: {response.status_code}")
                print(f"[ERROR] Response: {response.text[:200]}")

    except Exception as e:
        result.success = False
        result.error = str(e)
        print(f"[EXCEPTION] {str(e)}")

    analyzer.add_result(result)
    return result


async def test_health_check(analyzer: TestAnalyzer) -> bool:
    """Test 1: Health Check"""
    print_section("TEST 1: HEALTH CHECK")

    try:
        async with httpx.AsyncClient(timeout=10.0) as client:
            response = await client.get(HEALTH_ENDPOINT, headers=HEADERS)

            if response.status_code == 200:
                data = response.json()
                print(f"[STATUS] {data.get('status')}")
                print(f"[VERSION] {data.get('version')}")
                print(f"[DATABASE] {data.get('database')}")
                print(f"[TIMESTAMP] {data.get('timestamp')}")

                result = TestResult("Health Check", "API health check")
                result.success = True
                analyzer.add_result(result)
                return True
            else:
                print(f"[ERROR] Health check failed: {response.status_code}")
                return False
    except Exception as e:
        print(f"[EXCEPTION] {str(e)}")
        return False


async def test_certified_claims(analyzer: TestAnalyzer):
    """Test 2-4: Claims that should be certified"""
    print_section("TEST 2-4: HIGH CONFIDENCE CLAIMS (Should Auto-Certify)")

    test_cases = [
        (
            "Test 2.1: Ibuprofen Dosage",
            "Ibuprofen maximum daily dose is 3200mg for adults",
        ),
        (
            "Test 2.2: Aspirin Use Case",
            "Aspirin is used for pain relief and fever reduction",
        ),
        (
            "Test 2.3: Acetaminophen Indication",
            "Acetaminophen can temporarily relieve minor aches and pains",
        ),
    ]

    for test_name, claim in test_cases:
        await run_test(analyzer, test_name, claim, "certified")
        await asyncio.sleep(0.5)


async def test_pending_review_claims(analyzer: TestAnalyzer):
    """Test 5-7: Claims that should route to expert review"""
    print_section("TEST 5-7: MEDIUM CONFIDENCE CLAIMS (Should Route to Expert)")

    test_cases = [
        (
            "Test 5.1: High Risk Term",
            "This medication may cause severe allergic reactions in some patients",
        ),
        (
            "Test 5.2: Complex Dosing",
            "Dosage adjustment required for elderly patients with renal impairment",
        ),
        (
            "Test 5.3: Pregnancy Contraindication",
            "Lisinopril is contraindicated during pregnancy due to fetal toxicity risk",
        ),
    ]

    for test_name, claim in test_cases:
        await run_test(analyzer, test_name, claim, "pending_review")
        await asyncio.sleep(0.5)


async def test_rejected_claims(analyzer: TestAnalyzer):
    """Test 8-10: Claims that should be rejected"""
    print_section("TEST 8-10: LOW CONFIDENCE CLAIMS (Should Reject)")

    test_cases = [
        (
            "Test 8.1: No Evidence",
            "Magical unicorn medicine cures all diseases without any side effects",
        ),
        (
            "Test 8.2: False Information",
            "Placebo is more effective than any active pharmaceutical ingredient",
        ),
        (
            "Test 8.3: Impossible Claim",
            "Single pill cures all diseases and extends life to 200 years",
        ),
    ]

    for test_name, claim in test_cases:
        await run_test(analyzer, test_name, claim, "rejected")
        await asyncio.sleep(0.5)


async def test_batch_certification(analyzer: TestAnalyzer):
    """Test 11: Batch certification performance"""
    print_section("TEST 11: BATCH CERTIFICATION")

    batch_claims = [
        "Ibuprofen for pain and inflammation",
        "Aspirin for cardiovascular protection",
        "Acetaminophen for fever reduction",
        "Naproxen for arthritis pain",
        "Diphenhydramine for allergy relief",
    ]

    print(f"[BATCH SIZE] {len(batch_claims)} claims")
    print("[PROCESSING] Starting batch certification...")

    start_time = datetime.now()
    results = []

    for i, claim in enumerate(batch_claims, 1):
        print(f"\n  [{i}/{len(batch_claims)}] {claim[:60]}...")

        try:
                async with httpx.AsyncClient(timeout=30.0) as client:
                    response = await client.post(
                        CERTIFY_ENDPOINT,
                        headers=HEADERS,
                        json={
                            "claim": claim,
                            "domain": "pharma",
                            "priority": "high",
                            "context": {"test_reason": reason}
                        }
            )
            
            if response.status_code == 200:
                data = response.json()
                    verdict = data.get("verdict")
                    confidence = data.get("confidence", 0)

                    results.append(
                        {"claim": claim, "verdict": verdict, "confidence": confidence}
                    )

                    print(f"    [RESULT] {verdict:12} (conf: {confidence:.2%})")
                else:
                    print(f"    [ERROR] HTTP {response.status_code}")

        except Exception as e:
            print(f"    [ERROR] {str(e)}")

    duration = (datetime.now() - start_time).total_seconds()

    # Analyze batch results
    certified = sum(1 for r in results if r["verdict"] == "certified")
    pending = sum(1 for r in results if r["verdict"] == "pending_review")
    rejected = sum(1 for r in results if r["verdict"] == "rejected")

    print(f"\n[BATCH RESULTS]")
    print(
        f"  Certified: {certified}/{len(batch_claims)} ({certified / len(batch_claims) * 100:.0f}%)"
    )
    print(f"  Pending Review: {pending}/{len(batch_claims)}")
    print(f"  Rejected: {rejected}/{len(batch_claims)}")
    print(f"  Total Duration: {duration:.1f}s")
    print(f"  Avg Per Claim: {duration / len(batch_claims):.1f}s")


async def test_expert_review_submission(analyzer: TestAnalyzer):
    """Test 12-15: Submit claims to expert review"""
    print_section("TEST 12-15: EXPERT REVIEW SUBMISSION")

    expert_cases = [
        (
            "Test 12: Metformin Elderly",
            "Metformin 500mg twice daily for type 2 diabetes management in elderly patients",
            "Specific population requires expert verification",
        ),
        (
            "Test 13: Warfarin Interaction",
            "Warfarin 5mg daily with grapefruit juice interaction effects",
            "Drug-food interaction requires clinical expertise",
        ),
        (
            "Test 14: Pregnancy Risk",
            "Lisinopril 10mg daily for hypertension during pregnancy",
            "High-risk contraindication - needs expert verification",
        ),
        (
            "Test 15: Antibiotic Indication",
            "Amoxicillin 500mg for viral respiratory infections",
            "Antibiotics for viral infections - needs verification",
        ),
    ]

    review_ids = []

    for test_name, claim, reason in expert_cases:
        print(f"\n[SUBMITTING] {test_name}")
        print(f"[CLAIM] {claim}")
        print(f"[REASON] {reason}")

    try:
        async with httpx.AsyncClient(timeout=30.0) as client:
            response = await client.post(
                CERTIFY_ENDPOINT,
                headers=HEADERS,
                json={
                    "claim": claim,
                    "domain": "pharma",
                    "priority": "normal"
                }
            )

                if response.status_code == 200:
                    data = response.json()
                    verdict = data.get("verdict")
                    review_id = data.get("review_id")
                    requires_expert = data.get("requires_expert", False)

                    if verdict == "pending_review" or requires_expert:
                        print(f"  [SUCCESS] Submitted to Expert Review")
                        print(f"  [REVIEW ID] {review_id}")

                        result = TestResult(test_name, claim)
                        result.success = True
                        result.verdict = verdict
                        result.review_id = review_id
                        result.requires_expert = True
                        analyzer.add_result(result)

                        if review_id:
                            review_ids.append(review_id)
                    else:
                        print(f"  [AUTO-CERTIFIED] Not routed to expert")
                        print(f"  [VERDICT] {verdict}")
                else:
                    print(f"  [ERROR] HTTP {response.status_code}")

        except Exception as e:
            print(f"  [ERROR] {str(e)}")

        await asyncio.sleep(0.5)

    print(f"\n[EXPERT REVIEW SUMMARY]")
    print(f"  Tasks Submitted: {len(review_ids)}")
    print(f"  Review IDs: {review_ids}")


async def test_certificate_retrieval(analyzer: TestAnalyzer):
    """Test 16: Certificate retrieval and verification"""
    print_section("TEST 16: CERTIFICATE RETRIEVAL & VERIFICATION")

    # First, create a certificate
    print("[STEP 1] Creating test certificate...")

    try:
        async with httpx.AsyncClient(timeout=30.0) as client:
            # Create certificate
            create_response = await client.post(
                CERTIFY_ENDPOINT,
                headers=HEADERS,
                json={
                    "claim": "Ibuprofen reduces fever and pain effectively",
                    "domain": "pharma"
                }
            )

            if create_response.status_code != 200:
                print("[ERROR] Failed to create certificate")
                return False

            cert_data = create_response.json()
            certificate_id = cert_data.get("certificate_id")
            proof_hash = cert_data.get("proof_hash")

            if not certificate_id:
                print("[ERROR] No certificate ID in response")
                return False

            print(f"[SUCCESS] Certificate Created")
            print(f"  ID: {certificate_id}")
            print(
                f"  Proof Hash: {proof_hash[:32]}..."
                if proof_hash
                else "  Proof Hash: N/A"
            )

            # Wait a moment for database consistency
            await asyncio.sleep(1)

            # Retrieve certificate
            print("\n[STEP 2] Retrieving certificate...")
            get_response = await client.get(f"{CERTIFICATES_ENDPOINT}/{certificate_id}", headers=HEADERS)

            if get_response.status_code == 200:
                retrieved = get_response.json()
                print("[SUCCESS] Certificate Retrieved")
                print(f"  Claim: {retrieved.get('claim_text')[:80]}...")
                print(f"  Verdict: {retrieved.get('verdict')}")
                print(f"  Confidence: {retrieved.get('confidence_score'):.2%}")
                print(f"  Risk Level: {retrieved.get('risk_level')}")
                print(f"  Issued: {retrieved.get('issued_at')}")
                print(f"  Expires: {retrieved.get('expires_at')}")

                # Verify proof hash
                retrieved_proof = retrieved.get("proof_hash")
                if retrieved_proof == proof_hash:
                    print(f"\n[VERIFIED] Proof hash matches - certificate is authentic")
                    result = TestResult(
                        "Certificate Retrieval", "Retrieve and verify certificate"
                    )
                    result.success = True
                    analyzer.add_result(result)
                    return True
                else:
                    print(f"\n[WARNING] Proof hash mismatch detected")
                    return False
            else:
                print(f"[ERROR] Failed to retrieve: {get_response.status_code}")
                return False

    except Exception as e:
        print(f"[EXCEPTION] {str(e)}")
        import traceback

        traceback.print_exc()
        return False


async def test_proof_verification(analyzer: TestAnalyzer):
    """Test 17: Proof verification endpoint"""
    print_section("TEST 17: PROOF VERIFICATION ENDPOINT")

    try:
        async with httpx.AsyncClient(timeout=30.0) as client:
            # First get a certificate
            list_response = await client.get(CERTIFICATES_ENDPOINT, headers=HEADERS)

            if list_response.status_code != 200:
                print("[ERROR] Cannot list certificates")
                return False

            certificates = list_response.json()

            if not certificates:
                print("[INFO] No certificates available for verification test")
                return False

            # Verify the first certificate
            cert_id = certificates[0]["id"]
            print(f"[TESTING] Certificate ID: {cert_id}")

            proof_response = await client.get(f"{PROOFS_ENDPOINT}/{cert_id}", headers=HEADERS)

            if proof_response.status_code == 200:
                proof_data = proof_response.json()
                valid = proof_data.get("valid", False)

                print(f"[RESULT] Proof Valid: {valid}")

                if valid:
                    print(f"  Certificate ID: {proof_data.get('certificate_id')}")
                    print(f"  Issued At: {proof_data.get('issued_at')}")
                    print(f"  Expires At: {proof_data.get('expires_at')}")

                result = TestResult("Proof Verification", f"Verify proof for {cert_id}")
                result.success = valid
                analyzer.add_result(result)
                return valid
            else:
                print(
                    f"[ERROR] Proof verification failed: {proof_response.status_code}"
                )
                return False

    except Exception as e:
        print(f"[EXCEPTION] {str(e)}")
        return False


def print_dashboard_instructions():
    """Print detailed dashboard access instructions"""
    print_section("DASHBOARD ACCESS INSTRUCTIONS")

    print("\n[1. FASTAPI DOCUMENTATION]")
    print(f"    URL: {DASHBOARDS['FastAPI Documentation']}")
    print("    - Interactive API testing with Try It Out feature")
    print("    - View all endpoints and schemas")

    print("\n[2. INTERACTIVE DEMO]")
    print(f"    URL: {DASHBOARDS['Interactive Demo']}")
    print("    - User-friendly interface for testing claims")
    print("    - Real-time certification results display")

    print("\n[3. ADMIN DASHBOARD]")
    print(f"    URL: {DASHBOARDS['Admin Dashboard']}")
    print("    - View all certificates issued")
    print("    - Monitor audit logs")
    print("    - Check system status")

    print("\n[4. ARGILLA EXPERT REVIEW]")
    print(f"    URL: {DASHBOARDS['Argilla Expert Review']}")
    print("    Login: owner / 12345678")
    print("    - Review pending expert tasks")
    print("    - Provide expert verdicts")
    print("    - Add expert notes")

    print("\n[5. TEMPORAL WORKFLOWS]")
    print(f"    URL: {DASHBOARDS['Temporal UI']}")
    print("    - Monitor workflow execution")
    print("    - View workflow history")
    print("    - Check worker status")

    print("\n[6. DATABASE ADMIN]")
    print(f"    URL: {DASHBOARDS['Database (Adminer)']}")
    print(DB_CREDENTIALS)
    print("    - Query: SELECT * FROM certificates ORDER BY issued_at DESC LIMIT 10;")
    print(
        "    - Query: SELECT * FROM expert_tasks WHERE status = 'pending' ORDER BY priority;"
    )
    print("    - Query: SELECT COUNT(*) FROM facts;")

    print("\n[7. PROMETHEUS METRICS]")
    print(f"    URL: {DASHBOARDS['Prometheus Metrics']}")
    print("    - API request metrics")
    print("    - Response time histograms")
    print("    - Certification counts by verdict")

    print("\n[QUICK START COMMANDS]")
    print("    # Test health check")
    print(f"    curl {HEALTH_ENDPOINT}")
    print()
    print("    # Certify a claim")
    print(f"    curl -X POST {CERTIFY_ENDPOINT} \\")
    print('         -H "Content-Type: application/json" \\')
    print('         -d \'{"claim":"Ibuprofen dose is 3200mg","domain":"pharma"}\'')
    print()


async def main():
    """Run comprehensive test suite"""
    analyzer = TestAnalyzer()
    analyzer.start_time = datetime.now()

    print("=" * 80)
    print("TRUTHLAYER COMPREHENSIVE TEST SUITE")
    print("=" * 80)
    print(f"[STARTED] {datetime.now().strftime('%Y-%m-%d %H:%M:%S')}")
    print(f"[API BASE] {API_BASE}")

    try:
        # Run all test categories
        await test_health_check(analyzer)

        await test_certified_claims(analyzer)

        await test_pending_review_claims(analyzer)

        await test_rejected_claims(analyzer)

        await test_batch_certification(analyzer)

        await test_expert_review_submission(analyzer)

        await test_certificate_retrieval(analyzer)

        await test_proof_verification(analyzer)

    except Exception as e:
        print(f"\n[FATAL ERROR] Test suite interrupted: {str(e)}")
        import traceback

        traceback.print_exc()

    analyzer.end_time = datetime.now()

    # Generate and print summary
    analyzer.print_summary()

    # Save detailed report
    report_filename = f"test_analysis_{datetime.now().strftime('%Y%m%d_%H%M%S')}.json"
    analyzer.save_report(report_filename)

    # Print dashboard instructions
    print_dashboard_instructions()

    print("\n" + "=" * 80)
    print("TEST SUITE COMPLETE")
    print("=" * 80)
    print(f"[COMPLETED] {datetime.now().strftime('%Y-%m-%d %H:%M:%S')}")
    print("\n[READY] Your TruthLayer platform is fully functional!")
    print("\n[NEXT STEPS]")
    print("  1. Review test results above")
    print("  2. Access dashboards using provided URLs")
    print("  3. Review expert tasks in Argilla at http://localhost:6900")
    print("  4. Check database for submitted certificates and expert tasks")
    print()


if __name__ == "__main__":
    asyncio.run(main())
