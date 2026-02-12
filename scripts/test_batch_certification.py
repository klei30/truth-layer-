"""Test batch certification endpoint."""
import requests
import json
import time

BASE_URL = "http://localhost:8000"
API_KEY = "truthlayer_dev_key_2024"
HEADERS = {"X-API-Key": API_KEY, "Content-Type": "application/json"}

# Wait for server
print("Waiting for server to start...")
for i in range(30):
    try:
        resp = requests.get(f"{BASE_URL}/v1/health", timeout=2)
        if resp.status_code == 200:
            print("Server is ready!")
            break
    except:
        pass
    time.sleep(1)
else:
    print("Server not ready after 30s")
    exit(1)

# Test batch certification
print("\n" + "=" * 60)
print("BATCH CERTIFICATION TEST")
print("=" * 60)

batch_request = {
    "claims": [
        {
            "claim": "Ibuprofen is used to reduce fever and relieve mild pain.",
            "claim_id": "claim-001"
        },
        {
            "claim": "Acetaminophen can temporarily relieve minor aches and pains.",
            "claim_id": "claim-002"
        },
        {
            "claim": "Aspirin is commonly used as a blood thinner.",
            "claim_id": "claim-003"
        },
        {
            "claim": "Metformin is used to treat type 2 diabetes.",
            "claim_id": "claim-004"
        }
    ],
    "domain": "pharma",
    "priority": "normal"
}

print(f"\nSubmitting batch with {len(batch_request['claims'])} claims...")
start = time.time()

resp = requests.post(
    f"{BASE_URL}/v1/certify/batch",
    headers=HEADERS,
    json=batch_request,
    timeout=180
)

elapsed = time.time() - start

if resp.status_code == 200:
    data = resp.json()
    print(f"\n[SUCCESS] Batch completed in {elapsed:.2f}s")
    print(f"  Batch ID: {data['batch_id']}")
    print(f"  Total claims: {data['total_claims']}")
    print(f"  Processed: {data['processed']}")
    print(f"  Failed: {data['failed']}")
    print(f"  Certified: {data['certified_count']}")
    print(f"  Rejected: {data['rejected_count']}")
    print(f"  Pending review: {data['pending_review_count']}")
    print(f"  Processing time: {data['processing_time_seconds']}s")

    print("\nIndividual Results:")
    print("-" * 60)
    for result in data['results']:
        status = result['verdict'].upper()
        claim_preview = result['claim'][:50] + "..." if len(result['claim']) > 50 else result['claim']
        conf = result.get('confidence')
        conf_str = f"{conf:.2%}" if conf else "N/A"
        print(f"  [{result['claim_id']}] {status} (conf: {conf_str})")
        print(f"    {claim_preview}")
else:
    print(f"\n[FAILED] Status code: {resp.status_code}")
    print(f"Response: {resp.text[:500]}")

print("\n" + "=" * 60)
print("TEST COMPLETE")
print("=" * 60)
