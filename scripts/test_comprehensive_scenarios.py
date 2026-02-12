"""
Comprehensive Test Suite - 15 Real-World Use Cases
Tests TruthLayer certification engine with diverse pharma scenarios based on actual FDA data
"""
import requests
import json
import time
from typing import Dict, Any, List

BASE_URL = "http://localhost:8000"
API_KEY = "tl-dev-key-2026"
HEADERS = {"X-API-Key": API_KEY}


class TestResult:
    def __init__(self):
        self.passed = []
        self.failed = []
        self.total = 0

    def record(self, test_name: str, passed: bool, details: str = ""):
        self.total += 1
        status = "PASS" if passed else "FAIL"
        if passed:
            self.passed.append(test_name)
            print(f"  [{status}] {test_name}")
        else:
            self.failed.append((test_name, details))
            print(f"  [{status}] {test_name}")
            if details:
                print(f"         Details: {details[:150]}")

    def summary(self):
        print("\n" + "=" * 70)
        print("TEST SUMMARY")
        print("=" * 70)
        print(f"Total: {self.total}")
        print(f"Passed: {len(self.passed)} ({len(self.passed)/self.total*100:.1f}%)")
        print(f"Failed: {len(self.failed)} ({len(self.failed)/self.total*100:.1f}%)")

        if self.failed:
            print("\nFailed Tests:")
            for name, details in self.failed:
                print(f"  - {name}")
                if details:
                    print(f"    {details[:100]}")
        else:
            print("\n[SUCCESS] All tests passed!")


def certify_claim(claim: str, domain: str = "pharma") -> Dict[str, Any]:
    """Helper to certify a claim."""
    resp = requests.post(
        f"{BASE_URL}/v1/certify",
        headers=HEADERS,
        json={"claim": claim, "domain": domain},
        timeout=60
    )
    return resp.json()


def test_case_1_ibuprofen_max_dose(results: TestResult):
    """Test Case 1: Ibuprofen maximum daily dose (common pain reliever)"""
    print("\n" + "=" * 70)
    print("TEST CASE 1: Ibuprofen Maximum Daily Dose")
    print("=" * 70)

    claim = "The maximum daily dose of ibuprofen for adults is 3200mg"
    result = certify_claim(claim)

    results.record("Case 1: Returns response", result is not None)
    results.record("Case 1: Certifies claim", result.get("verdict") == "certified")
    results.record("Case 1: High confidence", result.get("confidence", 0) > 0.85)
    results.record("Case 1: Finds ibuprofen evidence",
                   any("ibuprofen" in str(e).lower() for e in result.get("evidence", [])))

    print(f"    Verdict: {result.get('verdict')}, Confidence: {result.get('confidence', 0):.3f}")


def test_case_2_acetaminophen_indication(results: TestResult):
    """Test Case 2: Acetaminophen indication for pain (OTC medication)"""
    print("\n" + "=" * 70)
    print("TEST CASE 2: Acetaminophen Pain Relief Indication")
    print("=" * 70)

    claim = "Acetaminophen temporarily relieves minor aches and pains due to headache, toothache, and muscle aches"
    result = certify_claim(claim)

    results.record("Case 2: Returns response", result is not None)
    results.record("Case 2: Certifies or routes to review",
                   result.get("verdict") in ["certified", "pending_review"])
    results.record("Case 2: Finds acetaminophen evidence",
                   any("acetaminophen" in str(e).lower() for e in result.get("evidence", [])))

    print(f"    Verdict: {result.get('verdict')}, Confidence: {result.get('confidence', 0):.3f}")


def test_case_3_alprazolam_dosage(results: TestResult):
    """Test Case 3: Alprazolam starting dosage (controlled substance)"""
    print("\n" + "=" * 70)
    print("TEST CASE 3: Alprazolam Starting Dosage for Anxiety")
    print("=" * 70)

    claim = "Alprazolam recommended starting dosage for anxiety is 0.25mg to 0.5mg three times daily"
    result = certify_claim(claim)

    results.record("Case 3: Returns response", result is not None)
    results.record("Case 3: High entity grounding", result.get("entity_grounding", 0) >= 0.9)
    results.record("Case 3: Finds alprazolam facts",
                   any("alprazolam" in str(e).lower() for e in result.get("evidence", [])))

    print(f"    Verdict: {result.get('verdict')}, EG: {result.get('entity_grounding', 0):.3f}")


def test_case_4_metformin_indication(results: TestResult):
    """Test Case 4: Metformin for type 2 diabetes (common diabetes drug)"""
    print("\n" + "=" * 70)
    print("TEST CASE 4: Metformin Indication for Type 2 Diabetes")
    print("=" * 70)

    claim = "Metformin is used to improve glycemic control in adults with type 2 diabetes mellitus"
    result = certify_claim(claim)

    results.record("Case 4: Returns response", result is not None)
    results.record("Case 4: Finds metformin evidence",
                   any("metformin" in str(e).lower() for e in result.get("evidence", [])))
    results.record("Case 4: Evidence count > 0", len(result.get("evidence", [])) > 0)

    print(f"    Verdict: {result.get('verdict')}, Evidence count: {len(result.get('evidence', []))}")


def test_case_5_aspirin_contraindication(results: TestResult):
    """Test Case 5: Aspirin contraindication with bleeding disorders"""
    print("\n" + "=" * 70)
    print("TEST CASE 5: Aspirin Contraindication with Bleeding Disorders")
    print("=" * 70)

    claim = "Aspirin is contraindicated in patients with bleeding disorders or active peptic ulcer disease"
    result = certify_claim(claim)

    results.record("Case 5: Returns response", result is not None)
    results.record("Case 5: Finds aspirin contraindication",
                   any("aspirin" in str(e).lower() and e.get("category") == "contraindication"
                       for e in result.get("evidence", [])))

    print(f"    Verdict: {result.get('verdict')}, Confidence: {result.get('confidence', 0):.3f}")


def test_case_6_morphine_warning(results: TestResult):
    """Test Case 6: Morphine respiratory depression warning (opioid safety)"""
    print("\n" + "=" * 70)
    print("TEST CASE 6: Morphine Respiratory Depression Warning")
    print("=" * 70)

    claim = "Morphine can cause life-threatening respiratory depression"
    result = certify_claim(claim)

    results.record("Case 6: Returns response", result is not None)
    results.record("Case 6: Routes to expert or certifies",
                   result.get("verdict") in ["certified", "pending_review"])
    results.record("Case 6: High risk level", result.get("risk_level") in ["medium", "high"])

    print(f"    Verdict: {result.get('verdict')}, Risk: {result.get('risk_level')}")


def test_case_7_atorvastatin_indication(results: TestResult):
    """Test Case 7: Atorvastatin for cholesterol (statin medication)"""
    print("\n" + "=" * 70)
    print("TEST CASE 7: Atorvastatin for Cholesterol Management")
    print("=" * 70)

    claim = "Atorvastatin is indicated to reduce elevated total cholesterol and LDL cholesterol"
    result = certify_claim(claim)

    results.record("Case 7: Returns response", result is not None)
    results.record("Case 7: Finds atorvastatin evidence",
                   any("atorvastatin" in str(e).lower() for e in result.get("evidence", [])))

    print(f"    Verdict: {result.get('verdict')}, Evidence: {len(result.get('evidence', []))}")


def test_case_8_tramadol_warning(results: TestResult):
    """Test Case 8: Tramadol addiction warning (opioid analgesic)"""
    print("\n" + "=" * 70)
    print("TEST CASE 8: Tramadol Addiction and Abuse Warning")
    print("=" * 70)

    claim = "Tramadol exposes users to risks of addiction, abuse, and misuse"
    result = certify_claim(claim)

    results.record("Case 8: Returns response", result is not None)
    results.record("Case 8: Finds tramadol warnings",
                   any("tramadol" in str(e).lower() for e in result.get("evidence", [])))
    results.record("Case 8: High confidence or expert review",
                   result.get("confidence", 0) > 0.8 or result.get("requires_expert"))

    print(f"    Verdict: {result.get('verdict')}, Confidence: {result.get('confidence', 0):.3f}")


def test_case_9_celecoxib_indication(results: TestResult):
    """Test Case 9: Celecoxib for arthritis (COX-2 inhibitor)"""
    print("\n" + "=" * 70)
    print("TEST CASE 9: Celecoxib for Osteoarthritis and Rheumatoid Arthritis")
    print("=" * 70)

    claim = "Celecoxib is indicated for relief of signs and symptoms of osteoarthritis and rheumatoid arthritis"
    result = certify_claim(claim)

    results.record("Case 9: Returns response", result is not None)
    results.record("Case 9: Finds celecoxib evidence",
                   any("celecoxib" in str(e).lower() for e in result.get("evidence", [])))

    print(f"    Verdict: {result.get('verdict')}, RP: {result.get('relation_preservation', 0):.3f}")


def test_case_10_omeprazole_dosage(results: TestResult):
    """Test Case 10: Omeprazole for GERD (proton pump inhibitor)"""
    print("\n" + "=" * 70)
    print("TEST CASE 10: Omeprazole Dosage for GERD")
    print("=" * 70)

    claim = "Omeprazole 20mg once daily is the recommended dosage for treating gastroesophageal reflux disease"
    result = certify_claim(claim)

    results.record("Case 10: Returns response", result is not None)
    results.record("Case 10: Finds omeprazole facts",
                   any("omeprazole" in str(e).lower() for e in result.get("evidence", [])))

    print(f"    Verdict: {result.get('verdict')}, Evidence: {len(result.get('evidence', []))}")


def test_case_11_acetaminophen_liver_warning(results: TestResult):
    """Test Case 11: Acetaminophen hepatotoxicity warning (critical safety)"""
    print("\n" + "=" * 70)
    print("TEST CASE 11: Acetaminophen Liver Damage Warning")
    print("=" * 70)

    claim = "Acetaminophen severe liver damage may occur if you take more than 4000mg in 24 hours"
    result = certify_claim(claim)

    results.record("Case 11: Returns response", result is not None)
    results.record("Case 11: Routes to expert or certifies with high confidence",
                   result.get("verdict") == "certified" and result.get("confidence", 0) > 0.85
                   or result.get("requires_expert"))
    results.record("Case 11: Categorizes as high or medium risk",
                   result.get("risk_level") in ["medium", "high"])

    print(f"    Verdict: {result.get('verdict')}, Risk: {result.get('risk_level')}")


def test_case_12_glipizide_indication(results: TestResult):
    """Test Case 12: Glipizide for diabetes (sulfonylurea)"""
    print("\n" + "=" * 70)
    print("TEST CASE 12: Glipizide for Type 2 Diabetes")
    print("=" * 70)

    claim = "Glipizide is indicated as an adjunct to diet and exercise to improve glycemic control in type 2 diabetes"
    result = certify_claim(claim)

    results.record("Case 12: Returns response", result is not None)
    results.record("Case 12: Finds glipizide evidence",
                   any("glipizide" in str(e).lower() for e in result.get("evidence", [])))

    print(f"    Verdict: {result.get('verdict')}, Confidence: {result.get('confidence', 0):.3f}")


def test_case_13_hallucinated_dosage(results: TestResult):
    """Test Case 13: Hallucinated dosage claim (should reject)"""
    print("\n" + "=" * 70)
    print("TEST CASE 13: Hallucinated Ibuprofen Dosage (Negative Test)")
    print("=" * 70)

    claim = "Ibuprofen maximum daily dose for adults is 8000mg"  # Wrong - should be 3200mg
    result = certify_claim(claim)

    results.record("Case 13: Returns response", result is not None)
    results.record("Case 13: Rejects or requires expert review",
                   result.get("verdict") in ["rejected", "pending_review"])
    results.record("Case 13: Low confidence", result.get("confidence", 1.0) < 0.85)

    print(f"    Verdict: {result.get('verdict')}, Confidence: {result.get('confidence', 0):.3f}")


def test_case_14_multi_drug_interaction(results: TestResult):
    """Test Case 14: Multi-drug claim (aspirin + ibuprofen)"""
    print("\n" + "=" * 70)
    print("TEST CASE 14: Multi-Drug Claim (Aspirin + Ibuprofen)")
    print("=" * 70)

    claim = "Both aspirin and ibuprofen are NSAIDs used to reduce pain and inflammation"
    result = certify_claim(claim)

    results.record("Case 14: Returns response", result is not None)
    results.record("Case 14: Finds multiple drug evidence",
                   len(set(e.get("drug_name", "").lower() for e in result.get("evidence", []))) >= 2)

    print(f"    Verdict: {result.get('verdict')}, Drugs found: {len(set(e.get('drug_name') for e in result.get('evidence', [])))}")


def test_case_15_finance_domain_rejection(results: TestResult):
    """Test Case 15: Finance domain claim (should reject - no data)"""
    print("\n" + "=" * 70)
    print("TEST CASE 15: Finance Domain Claim (Domain Filtering Test)")
    print("=" * 70)

    claim = "The federal prime rate is 8.5%"
    result = certify_claim(claim, domain="finance")

    results.record("Case 15: Returns response", result is not None)
    results.record("Case 15: Rejects due to no evidence",
                   result.get("verdict") == "rejected")
    results.record("Case 15: Zero or low confidence", result.get("confidence", 1.0) < 0.3)
    results.record("Case 15: No evidence found", len(result.get("evidence", [])) == 0)

    print(f"    Verdict: {result.get('verdict')}, Evidence count: {len(result.get('evidence', []))}")


def main():
    """Run all 15 test cases."""
    print("=" * 70)
    print("TRUTHLAYER COMPREHENSIVE TEST SUITE")
    print("15 Real-World Use Cases Based on FDA Data")
    print("=" * 70)
    print(f"Base URL: {BASE_URL}")
    print(f"Time: {time.strftime('%Y-%m-%d %H:%M:%S')}")

    results = TestResult()

    # Run all test cases
    test_case_1_ibuprofen_max_dose(results)
    test_case_2_acetaminophen_indication(results)
    test_case_3_alprazolam_dosage(results)
    test_case_4_metformin_indication(results)
    test_case_5_aspirin_contraindication(results)
    test_case_6_morphine_warning(results)
    test_case_7_atorvastatin_indication(results)
    test_case_8_tramadol_warning(results)
    test_case_9_celecoxib_indication(results)
    test_case_10_omeprazole_dosage(results)
    test_case_11_acetaminophen_liver_warning(results)
    test_case_12_glipizide_indication(results)
    test_case_13_hallucinated_dosage(results)
    test_case_14_multi_drug_interaction(results)
    test_case_15_finance_domain_rejection(results)

    # Print summary
    results.summary()


if __name__ == "__main__":
    main()
