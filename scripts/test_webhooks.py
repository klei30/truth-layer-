"""Test webhook endpoints."""
import requests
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

print("\n" + "=" * 60)
print("WEBHOOK API TEST")
print("=" * 60)

# Test 1: List webhook events
print("\n1. Listing available webhook events...")
resp = requests.get(f"{BASE_URL}/v1/webhooks/events", headers=HEADERS)
if resp.status_code == 200:
    events = resp.json()["events"]
    print(f"   [OK] Found {len(events)} event types:")
    for event in events:
        print(f"       - {event['type']}: {event['description'][:50]}...")
else:
    print(f"   [FAIL] Status: {resp.status_code}")

# Test 2: Register a webhook
print("\n2. Registering a webhook...")
register_data = {
    "url": "https://httpbin.org/post",
    "secret": "test-secret-123",
    "events": ["certification.certified", "certification.rejected"]
}
resp = requests.post(f"{BASE_URL}/v1/webhooks/register", headers=HEADERS, json=register_data)
if resp.status_code == 200:
    data = resp.json()
    webhook_id = data["webhook_id"]
    print(f"   [OK] Webhook registered: {webhook_id}")
    print(f"       URL: {data['url']}")
    print(f"       Events: {data['events']}")
else:
    print(f"   [FAIL] Status: {resp.status_code}")
    print(f"   Response: {resp.text}")
    webhook_id = None

# Test 3: List webhooks
print("\n3. Listing registered webhooks...")
resp = requests.get(f"{BASE_URL}/v1/webhooks/", headers=HEADERS)
if resp.status_code == 200:
    data = resp.json()
    print(f"   [OK] Found {data['count']} webhook(s)")
    for wh in data["webhooks"]:
        print(f"       - {wh['webhook_id']}: {wh['url']}")
else:
    print(f"   [FAIL] Status: {resp.status_code}")

# Test 4: Test webhook
print("\n4. Testing webhook URL...")
test_data = {
    "url": "https://httpbin.org/post",
    "secret": "test-secret-123"
}
resp = requests.post(f"{BASE_URL}/v1/webhooks/test", headers=HEADERS, json=test_data)
if resp.status_code == 200:
    data = resp.json()
    if data["success"]:
        print(f"   [OK] Webhook test successful (status: {data['status_code']})")
    else:
        print(f"   [WARN] Webhook test failed: {data['message']}")
else:
    print(f"   [FAIL] Status: {resp.status_code}")

# Test 5: Unregister webhook
if webhook_id:
    print(f"\n5. Unregistering webhook {webhook_id}...")
    resp = requests.delete(f"{BASE_URL}/v1/webhooks/{webhook_id}", headers=HEADERS)
    if resp.status_code == 200:
        print(f"   [OK] Webhook unregistered")
    else:
        print(f"   [FAIL] Status: {resp.status_code}")

# Test 6: Verify webhook removed
print("\n6. Verifying webhook was removed...")
resp = requests.get(f"{BASE_URL}/v1/webhooks/", headers=HEADERS)
if resp.status_code == 200:
    data = resp.json()
    print(f"   [OK] Remaining webhooks: {data['count']}")
else:
    print(f"   [FAIL] Status: {resp.status_code}")

print("\n" + "=" * 60)
print("WEBHOOK TEST COMPLETE")
print("=" * 60)
