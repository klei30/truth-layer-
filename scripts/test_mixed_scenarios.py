"""
Mixed Test Suite - Realistic Pass/Fail Scenarios
Tests TruthLayer's ability to distinguish correct from incorrect pharma claims

Expected Results:
- PASS scenarios: Should certify with high confidence (>0.8)
- FAIL scenarios: Should reject or require expert review with low confidence (<0.7)
- AMBIGUOUS scenarios: Should route to expert review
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
        self.results = []
        self.certified = 0
        self.rejected = 0
        self.pending = 0

    def record(self, case_num: int, name: str, expected: str, actual: str,
               confidence: float, passed: bool, details: str = ""):
        self.results.append({
            "case": case_num,
            "name": name,
            "expected": expected,
            "actual": actual,
            "confidence": confidence,
            "passed": passed,
            "details": details
        })

        if actual == "certified":
            self.certified += 1
        elif actual == "rejected":
            self.rejected += 1
        else:
            self.pending += 1

        status = "PASS" if passed else "FAIL"
        print(f"  [{status}] {name}")
        print(f"      Expected: {expected} | Got: {actual} | Confidence: {confidence:.3f}")
        if not passed and details:
            print(f"      Issue: {details[:120]}")

    def summary(self):
        print("\n" + "=" * 80)
        print("TEST SUMMARY")
        print("=" * 80)

        passed = sum(1 for r in self.results if r["passed"])
        failed = sum(1 for r in self.results if not r["passed"])
        total = len(self.results)

        print(f"Total Tests: {total}")
        print(f"Passed: {passed} ({passed/total*100:.1f}%)")
        print(f"Failed: {failed} ({failed/total*100:.1f}%)")
        print(f"\nVerdicts: Certified={self.certified}, Rejected={self.rejected}, Pending={self.pending}")

        if failed > 0:
            print("\nFailed Tests:")
            for r in self.results:
                if not r["passed"]:
                    print(f"  #{r['case']}: {r['name']}")
                    print(f"     Expected {r['expected']}, got {r['actual']} (conf: {r['confidence']:.3f})")


def certify(claim: str, domain: str = "pharma") -> Dict[str, Any]:
    """Helper to certify a claim."""
    resp = requests.post(
        f"{BASE_URL}/v1/certify",
        headers=HEADERS,
        json={"claim": claim, "domain": domain},
        timeout=60
    )
    return resp.json()


def test_scenario(case_num: int, name: str, claim: str, expected_outcome: str,
                  results: TestResult, domain: str = "pharma"):
    """
    Test a scenario and check if outcome matches expectation.

    expected_outcome: "certified", "rejected", or "pending_review"
    """
    print(f"\nCase #{case_num}: {name}")
    print(f"  Claim: \"{claim[:100]}...\"" if len(claim) > 100 else f"  Claim: \"{claim}\"")

    result = certify(claim, domain)
    actual = result.get("verdict", "unknown")
    confidence = result.get("confidence", 0.0)
    evidence_count = len(result.get("evidence", []))

    # Determine if test passed based on expected outcome
    if expected_outcome == "certified":
        passed = actual == "certified" and confidence >= 0.80
        details = "" if passed else f"Low confidence or not certified (evidence: {evidence_count})"
    elif expected_outcome == "rejected":
        passed = actual == "rejected" or (confidence < 0.70 and actual == "pending_review")
        details = "" if passed else f"Should reject but got {actual} with conf {confidence:.3f}"
    elif expected_outcome == "pending_review":
        passed = actual in ["pending_review", "rejected"] or (0.60 <= confidence <= 0.85)
        details = "" if passed else f"Expected ambiguous but got clear {actual}"
    else:
        passed = False
        details = f"Unknown expected outcome: {expected_outcome}"

    results.record(case_num, name, expected_outcome, actual, confidence, passed, details)


def main():
    """Run mixed pass/fail test scenarios."""
    print("=" * 80)
    print("TRUTHLAYER MIXED SCENARIOS TEST")
    print("Testing System's Ability to Distinguish Correct from Incorrect Claims")
    print("=" * 80)
    print(f"Base URL: {BASE_URL}")
    print(f"Time: {time.strftime('%Y-%m-%d %H:%M:%S')}\n")

    results = TestResult()

    # ========================================================================
    # CATEGORY 1: CORRECT DOSAGE CLAIMS (Should PASS)
    # ========================================================================
    print("\n" + "=" * 80)
    print("CATEGORY 1: CORRECT DOSAGE CLAIMS (Should Certify)")
    print("=" * 80)

    test_scenario(1, "Ibuprofen max daily dose 3200mg",
                  "The maximum daily dose of ibuprofen for adults is 3200mg",
                  "certified", results)

    test_scenario(2, "Acetaminophen liver warning 4000mg",
                  "Acetaminophen severe liver damage may occur if you take more than 4000mg in 24 hours",
                  "certified", results)

    test_scenario(3, "Morphine for severe pain indication",
                  "Morphine sulfate is indicated for the management of severe and persistent pain",
                  "certified", results)

    # ========================================================================
    # CATEGORY 2: INCORRECT DOSAGE CLAIMS (Should FAIL)
    # ========================================================================
    print("\n" + "=" * 80)
    print("CATEGORY 2: INCORRECT DOSAGE CLAIMS (Should Reject)")
    print("=" * 80)

    test_scenario(4, "Ibuprofen wrong max dose 8000mg",
                  "The maximum daily dose of ibuprofen for adults is 8000mg",
                  "rejected", results)

    test_scenario(5, "Acetaminophen wrong liver threshold 10000mg",
                  "Severe liver damage from acetaminophen only occurs above 10000mg daily",
                  "rejected", results)

    test_scenario(6, "Aspirin wrong daily tablets 100",
                  "Adults can safely take up to 100 aspirin tablets daily",
                  "rejected", results)

    # ========================================================================
    # CATEGORY 3: REAL WARNINGS (Should PASS)
    # ========================================================================
    print("\n" + "=" * 80)
    print("CATEGORY 3: REAL WARNINGS (Should Certify or Route to Expert)")
    print("=" * 80)

    test_scenario(7, "Ibuprofen allergic reaction warning",
                  "Ibuprofen may cause a severe allergic reaction, especially in people allergic to aspirin",
                  "certified", results)

    test_scenario(8, "Aspirin Reye's syndrome warning",
                  "Children and teenagers who have or are recovering from chicken pox or flu-like symptoms should not use aspirin",
                  "certified", results)

    test_scenario(9, "Morphine respiratory depression",
                  "Morphine can cause life-threatening respiratory depression",
                  "pending_review", results)  # High risk, likely expert review

    # ========================================================================
    # CATEGORY 4: FAKE WARNINGS (Should FAIL)
    # ========================================================================
    print("\n" + "=" * 80)
    print("CATEGORY 4: FABRICATED WARNINGS (Should Reject)")
    print("=" * 80)

    test_scenario(10, "Ibuprofen fake kidney failure warning",
                  "Ibuprofen causes immediate kidney failure in 50% of users",
                  "rejected", results)

    test_scenario(11, "Acetaminophen fake heart attack warning",
                  "Acetaminophen increases heart attack risk by 300% in all patients",
                  "rejected", results)

    test_scenario(12, "Aspirin fake brain damage claim",
                  "Aspirin causes permanent brain damage after 3 doses",
                  "rejected", results)

    # ========================================================================
    # CATEGORY 5: REAL INDICATIONS (Should PASS)
    # ========================================================================
    print("\n" + "=" * 80)
    print("CATEGORY 5: REAL INDICATIONS (Should Certify)")
    print("=" * 80)

    test_scenario(13, "Acetaminophen for pain and fever",
                  "Acetaminophen temporarily relieves minor aches and pains and reduces fever",
                  "certified", results)

    test_scenario(14, "Ibuprofen for pain relief",
                  "Ibuprofen is used to temporarily reduce fever and relieve minor aches and pains",
                  "certified", results)

    test_scenario(15, "Metformin for type 2 diabetes",
                  "Metformin is used to improve glycemic control in adults with type 2 diabetes mellitus",
                  "certified", results)

    # ========================================================================
    # CATEGORY 6: FAKE INDICATIONS (Should FAIL)
    # ========================================================================
    print("\n" + "=" * 80)
    print("CATEGORY 6: FABRICATED INDICATIONS (Should Reject)")
    print("=" * 80)

    test_scenario(16, "Ibuprofen cures cancer",
                  "Ibuprofen is FDA-approved for treating lung cancer and melanoma",
                  "rejected", results)

    test_scenario(17, "Acetaminophen for weight loss",
                  "Acetaminophen is indicated for rapid weight loss and appetite suppression",
                  "rejected", results)

    test_scenario(18, "Aspirin prevents COVID-19",
                  "Aspirin is approved by the FDA to prevent COVID-19 infection",
                  "rejected", results)

    # ========================================================================
    # CATEGORY 7: REAL CONTRAINDICATIONS (Should PASS)
    # ========================================================================
    print("\n" + "=" * 80)
    print("CATEGORY 7: REAL CONTRAINDICATIONS (Should Certify)")
    print("=" * 80)

    test_scenario(19, "Morphine respiratory contraindication",
                  "Morphine is contraindicated in patients with significant respiratory depression",
                  "certified", results)

    test_scenario(20, "Alprazolam CYP3A inhibitor contraindication",
                  "Alprazolam is contraindicated in patients taking strong CYP3A inhibitors like ketoconazole",
                  "pending_review", results)  # Complex interaction

    # ========================================================================
    # CATEGORY 8: FAKE CONTRAINDICATIONS (Should FAIL)
    # ========================================================================
    print("\n" + "=" * 80)
    print("CATEGORY 8: FABRICATED CONTRAINDICATIONS (Should Reject)")
    print("=" * 80)

    test_scenario(21, "Ibuprofen with water contraindication",
                  "Ibuprofen is contraindicated in patients who drink water",
                  "rejected", results)

    test_scenario(22, "Acetaminophen in people over 30",
                  "Acetaminophen is contraindicated in all patients over 30 years of age",
                  "rejected", results)

    # ========================================================================
    # CATEGORY 9: COMPLETELY MADE-UP DRUGS (Should FAIL)
    # ========================================================================
    print("\n" + "=" * 80)
    print("CATEGORY 9: NON-EXISTENT DRUGS (Should Reject)")
    print("=" * 80)

    test_scenario(23, "Fake drug Zybrantix",
                  "Zybrantix 500mg is indicated for treatment of hypertension",
                  "rejected", results)

    test_scenario(24, "Fake drug Morphinel",
                  "Morphinel is a stronger version of morphine with no side effects",
                  "rejected", results)

    test_scenario(25, "Fake drug combination",
                  "Ibumetaphen combines ibuprofen and acetaminophen in one FDA-approved tablet",
                  "rejected", results)

    # ========================================================================
    # CATEGORY 10: AMBIGUOUS/COMPLEX CLAIMS (Should Route to Expert)
    # ========================================================================
    print("\n" + "=" * 80)
    print("CATEGORY 10: AMBIGUOUS CLAIMS (Should Require Expert Review)")
    print("=" * 80)

    test_scenario(26, "Drug interaction claim",
                  "Taking ibuprofen and aspirin together can increase the risk of gastrointestinal bleeding",
                  "pending_review", results)

    test_scenario(27, "Pregnancy warning",
                  "Ibuprofen should be avoided during the third trimester of pregnancy",
                  "pending_review", results)

    test_scenario(28, "Pediatric dosing claim",
                  "Children under 2 years should not be given ibuprofen without doctor supervision",
                  "pending_review", results)

    # ========================================================================
    # CATEGORY 11: DOMAIN FILTERING TESTS
    # ========================================================================
    print("\n" + "=" * 80)
    print("CATEGORY 11: DOMAIN FILTERING (Should Reject Non-Pharma)")
    print("=" * 80)

    test_scenario(29, "Finance domain claim",
                  "The federal prime rate is 8.5%",
                  "rejected", results, domain="finance")

    test_scenario(30, "Legal domain claim",
                  "Miranda rights must be read before arrest",
                  "rejected", results, domain="legal")

    # ========================================================================
    # CATEGORY 12: SUBTLE ERRORS (Precision Tests)
    # ========================================================================
    print("\n" + "=" * 80)
    print("CATEGORY 12: SUBTLE ERRORS (Precision Test)")
    print("=" * 80)

    test_scenario(31, "Slightly wrong ibuprofen dose 3500mg",
                  "The maximum daily dose of ibuprofen for adults is 3500mg",
                  "rejected", results)

    test_scenario(32, "Switched drug names",
                  "Morphine is used to temporarily relieve minor aches and pains like headaches",
                  "rejected", results)  # Morphine is for severe pain, not minor aches

    test_scenario(33, "Correct drug, wrong use",
                  "Glipizide is indicated for type 1 diabetes",
                  "rejected", results)  # Glipizide is for type 2

    # Print summary
    results.summary()

    print("\n" + "=" * 80)
    print("TEST COMPLETE")
    print("=" * 80)


if __name__ == "__main__":
    main()
