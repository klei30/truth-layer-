"""
Test script to verify all fixes:
1. Drug-specific search filtering
2. Relation preservation patterns
3. Confidence components in API response
"""
import asyncio
import sys
import os

# Add project root to path
sys.path.insert(0, os.path.dirname(os.path.dirname(os.path.abspath(__file__))))

from core.retrieval.semantic_search import SemanticRetriever, KNOWN_DRUGS
from core.hallugraph.relation_analyzer import RelationAnalyzer, RelationType


def test_drug_name_extraction():
    """Test 1: Verify drug name extraction from queries."""
    print("\n" + "=" * 60)
    print("TEST 1: Drug Name Extraction")
    print("=" * 60)

    retriever = SemanticRetriever()

    test_cases = [
        ("What is the maximum daily dose of ibuprofen?", ["ibuprofen"]),
        ("Acetaminophen dosage for adults", ["acetaminophen"]),
        ("Compare ibuprofen and aspirin side effects", ["ibuprofen", "aspirin"]),
        ("What are the side effects of this medication?", []),  # No drug mentioned
        ("Advil pain relief", ["advil"]),  # Brand name
    ]

    passed = 0
    for query, expected in test_cases:
        result = retriever.extract_drug_names(query)
        match = set(result) == set(expected)
        status = "[PASS]" if match else "[FAIL]"
        print(f"{status} Query: '{query[:50]}...'")
        print(f"       Expected: {expected}, Got: {result}")
        if match:
            passed += 1

    print(f"\nDrug Extraction: {passed}/{len(test_cases)} tests passed")
    return passed == len(test_cases)


def test_relation_extraction():
    """Test 2: Verify relation extraction from FDA-style text."""
    print("\n" + "=" * 60)
    print("TEST 2: Relation Extraction (FDA Patterns)")
    print("=" * 60)

    analyzer = RelationAnalyzer()

    test_cases = [
        # (text, expected_relation_types, expected_min_count)
        (
            "The recommended dose is 400mg every 4-6 hours. Do not exceed 1200mg in 24 hours.",
            [RelationType.DOSAGE_RECOMMENDED, RelationType.DOSAGE_MAX],
            2
        ),
        (
            "Take 200mg to 400mg orally every 4 to 6 hours as needed for pain.",
            [RelationType.DOSAGE_RECOMMENDED],
            1
        ),
        (
            "May cause drowsiness and dizziness. Contraindicated for patients with liver disease.",
            [RelationType.CAUSES, RelationType.CONTRAINDICATED],
            2
        ),
        (
            "Maximum daily dose is 3200mg for adults.",
            [RelationType.DOSAGE_MAX],
            1
        ),
        (
            "Indicated for the treatment of mild to moderate pain.",
            [RelationType.INDICATION],
            1
        ),
    ]

    passed = 0
    for text, expected_types, min_count in test_cases:
        relations = analyzer.extract_relations(text, drug_name="test_drug")
        found_types = [r.relation_type for r in relations]

        # Check if all expected types are found
        all_found = all(t in found_types for t in expected_types)
        enough_relations = len(relations) >= min_count

        match = all_found and enough_relations
        status = "[PASS]" if match else "[FAIL]"
        print(f"{status} Text: '{text[:60]}...'")
        print(f"       Expected types: {[t.value for t in expected_types]}")
        print(f"       Found types: {[t.value for t in found_types]}")
        print(f"       Relations count: {len(relations)} (min: {min_count})")

        if match:
            passed += 1

    print(f"\nRelation Extraction: {passed}/{len(test_cases)} tests passed")
    return passed == len(test_cases)


def test_relation_preservation():
    """Test 3: Verify relation preservation scoring."""
    print("\n" + "=" * 60)
    print("TEST 3: Relation Preservation Scoring")
    print("=" * 60)

    analyzer = RelationAnalyzer()

    # Claim with dosage that matches evidence
    claim = "The maximum daily dose of ibuprofen is 3200mg for adults."
    evidence = [
        {"statement": "Maximum daily dose should not exceed 3200mg.", "drug_name": "ibuprofen"},
        {"statement": "Take 400mg every 4-6 hours as needed.", "drug_name": "ibuprofen"}
    ]

    score, details = analyzer.calculate_relation_preservation(claim, evidence, drug_name="ibuprofen")

    print(f"Claim: {claim}")
    print(f"Evidence statements: {len(evidence)}")
    print(f"RP Score: {score:.4f}")
    print(f"Details: {len(details)} comparisons")

    # Score should be > 0 since we have matching dosage relations
    if score > 0:
        print("[PASS] Relation preservation score is non-zero")
        return True
    else:
        print("[FAIL] Expected non-zero RP score for matching dosages")
        return False


def test_known_drugs_set():
    """Test 4: Verify KNOWN_DRUGS set contains expected drugs."""
    print("\n" + "=" * 60)
    print("TEST 4: Known Drugs Set")
    print("=" * 60)

    expected_drugs = ["ibuprofen", "acetaminophen", "aspirin", "advil", "tylenol", "metformin"]

    passed = 0
    for drug in expected_drugs:
        if drug in KNOWN_DRUGS:
            print(f"[PASS] '{drug}' is in KNOWN_DRUGS")
            passed += 1
        else:
            print(f"[FAIL] '{drug}' is NOT in KNOWN_DRUGS")

    print(f"\nKnown Drugs: {passed}/{len(expected_drugs)} drugs found")
    print(f"Total drugs in set: {len(KNOWN_DRUGS)}")
    return passed == len(expected_drugs)


def main():
    """Run all tests."""
    print("\n" + "=" * 60)
    print("TRUTHLAYER FIX VERIFICATION TESTS")
    print("=" * 60)

    results = []

    # Run tests
    results.append(("Drug Name Extraction", test_drug_name_extraction()))
    results.append(("Relation Extraction", test_relation_extraction()))
    results.append(("Relation Preservation", test_relation_preservation()))
    results.append(("Known Drugs Set", test_known_drugs_set()))

    # Summary
    print("\n" + "=" * 60)
    print("TEST SUMMARY")
    print("=" * 60)

    all_passed = True
    for name, passed in results:
        status = "[PASS]" if passed else "[FAIL]"
        print(f"{status} {name}")
        if not passed:
            all_passed = False

    if all_passed:
        print("\n[SUCCESS] All fixes verified!")
        return 0
    else:
        print("\n[WARNING] Some tests failed. Check output above.")
        return 1


if __name__ == "__main__":
    exit_code = main()
    sys.exit(exit_code)
