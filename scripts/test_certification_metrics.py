"""Test certification with metrics."""
import requests
import json

BASE_URL = "http://localhost:8000"
API_KEY = "truthlayer_dev_key_2024"

# Run a certification
print("Running certification...")
resp = requests.post(
    f"{BASE_URL}/v1/certify",
    headers={"X-API-Key": API_KEY, "Content-Type": "application/json"},
    json={"claim": "Ibuprofen is used to reduce fever.", "domain": "pharma"},
    timeout=60
)
data = resp.json()
print(f"Verdict: {data.get('verdict')}")
print(f"Confidence: {data.get('confidence')}")

# Check metrics
print("\nChecking metrics...")
metrics_resp = requests.get(f"{BASE_URL}/metrics")
metrics = metrics_resp.text

# Look for our custom metrics
for line in metrics.split('\n'):
    if 'truthlayer_certifications_total' in line and '{' in line:
        print(f"  {line}")
    if 'truthlayer_certification_duration_seconds' in line and 'count' in line:
        print(f"  {line}")
    if 'truthlayer_evidence_searches_total' in line and '{' in line:
        print(f"  {line}")

print("\nMetrics test complete!")
