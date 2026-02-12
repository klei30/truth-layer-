# TruthLayer API Documentation

## Table of Contents

1. [Overview](#1-overview)
2. [Quick Start](#2-quick-start)
3. [Authentication](#3-authentication)
4. [SDKs](#4-sdks)
5. [API Reference](#5-api-reference)
6. [Certification Workflow](#6-certification-workflow)
7. [Webhooks](#7-webhooks)
8. [Billing & Usage](#8-billing--usage)
9. [Best Practices](#9-best-practices)
10. [Architecture](#10-architecture)
11. [Troubleshooting](#11-troubleshooting)

---

## 1. Overview

TruthLayer is a commercial claim verification API platform. Developers sign up on our hosted dashboard, generate API keys, and integrate claim verification into their applications using our SDKs or REST API.

### Platform Model

```
┌─────────────────────────────────────────────────────────────────┐
│                     TruthLayer Platform                         │
│                                                                 │
│   ┌─────────────┐     ┌─────────────┐     ┌──────────────┐     │
│   │  Developer  │────▶│  Dashboard  │────▶│  API Keys    │     │
│   │  signs up   │     │  (hosted)   │     │  generated   │     │
│   └─────────────┘     └─────────────┘     └──────────────┘     │
│                                                    │            │
│                                                    ▼            │
│   ┌─────────────────────────────────────────────────────────┐  │
│   │                     Developer Uses                       │  │
│   │  ┌─────────┐   ┌─────────┐   ┌─────────┐   ┌─────────┐ │  │
│   │  │   SDK   │   │  REST   │   │ Webhooks│   │  Docs   │ │  │
│   │  │         │   │   API   │   │         │   │         │ │  │
│   │  └─────────┘   └─────────┘   └─────────┘   └─────────┘ │  │
│   └─────────────────────────────────────────────────────────┘  │
│                                                                 │
└─────────────────────────────────────────────────────────────────┘
```

### Key Features

- **Claim Verification API**: Verify claims against authoritative sources
- **HalluGraph Detection**: Entity Grounding (EG) and Relation Preservation (RP)
- **Cryptographic Proofs**: Tamper-evident certificates
- **Real-time & Async**: Immediate and long-running verification
- **Webhooks**: Event notifications for integration
- **Usage Tracking**: Real-time usage analytics
- **Multi-tenant**: Isolated environments per developer account

### Base URL

```
https://api.truthlayer.com/v1
```

---

## 2. Quick Start

### Step 1: Create Account

1. Go to [https://dashboard.truthlayer.com](https://dashboard.truthlayer.com)
2. Sign up with email or SSO
3. Verify your email address

### Step 2: Get API Key

1. Navigate to **Settings → API Keys**
2. Click **Generate New Key**
3. Copy your secret key (shown only once)

### Step 3: Install SDK

```bash
# Python
pip install truthlayer

# Node.js
npm install truthlayer

# Go
go get github.com/truthlayer/truthlayer-go

# Ruby
gem install truthlayer
```

### Step 4: Make Your First Request

```python
from truthlayer import TruthLayer

client = TruthLayer(api_key="tl_sk_...")

result = client.certify(
    claim="Ibuprofen maximum daily dose is 3200mg for adults",
    domain="pharma"
)

print(f"Verdict: {result.verdict}")
print(f"Certificate: {result.certificate_id}")
```

---

## 3. Authentication

### API Key Types

| Key Type | Prefix | Usage | Scope |
|----------|--------|-------|-------|
| Secret Key | `tl_sk_` | Server-side only | Full access |
| Publishable Key | `tl_pk_` | Client-side | Verification only |
| Restricted Key | `tl_rk_` | Limited access | Specific endpoints |

### Getting Your API Key

API keys are managed through your [Dashboard](https://dashboard.truthlayer.com/settings/api-keys):

```
Dashboard → Settings → API Keys → Generate Key
```

### Using Your API Key

#### Python SDK (Recommended)

```python
from truthlayer import TruthLayer

client = TruthLayer(
    api_key="tl_sk_your_secret_key_here",
    environment="production"  # or "sandbox"
)
```

#### REST API Header

```bash
curl -X POST "https://api.truthlayer.com/v1/certify" \
  -H "Content-Type: application/json" \
  -H "Authorization: Bearer tl_sk_your_secret_key_here" \
  -d '{"claim": "Your claim here", "domain": "pharma"}'
```

### Environment Selection

```python
# Production (real verifications)
client = TruthLayer(api_key="tl_sk_prod_...", environment="production")

# Sandbox (testing, no charges)
client = TruthLayer(api_key="tl_sk_test_...", environment="sandbox")
```

### Security Best Practices

```python
# ❌ Never expose secret keys in client-side code
# ❌ Don't commit keys to version control
# ✅ Use environment variables
# ✅ Rotate keys regularly
# ✅ Use restricted keys for limited access
```

---

## 4. SDKs

### 4.1 Python SDK

#### Installation

```bash
pip install truthlayer
```

#### Initialization

```python
from truthlayer import TruthLayer
from truthlayer.errors import TruthLayerError

# Initialize client
client = TruthLayer(
    api_key="tl_sk_your_key_here",
    environment="production",  # or "sandbox"
    timeout=30.0  # Request timeout in seconds
)

# Or with custom configuration
client = TruthLayer(
    api_key="tl_sk_your_key_here",
    environment="production",
    max_retries=3,
    request_idempotency_key="unique-key"  # For idempotent requests
)
```

#### Certify a Claim

```python
from truthlayer import TruthLayer
from truthlayer.models import ClaimRequest

client = TruthLayer(api_key="tl_sk_...")

# Simple certification
result = client.certify(
    claim="Ibuprofen maximum daily dose is 3200mg for adults",
    domain="pharma"
)

print(f"Verdict: {result.verdict}")
print(f"Confidence: {result.confidence:.2%}")
print(f"Certificate ID: {result.certificate_id}")
print(f"Proof Hash: {result.proof_hash}")

# With context
result = client.certify(
    claim="Aspirin dosage for adults",
    domain="pharma",
    context={
        "patient_age": "adult",
        "drug_form": "tablet"
    }
)
```

#### Batch Certification

```python
from truthlayer import TruthLayer

client = TruthLayer(api_key="tl_sk_...")

claims = [
    "Ibuprofen maximum daily dose is 3200mg for adults",
    "Acetaminophen can relieve pain and fever",
    "Aspirin should not be given to children"
]

result = client.certify_batch(
    claims=claims,
    domain="pharma"
)

print(f"Total: {result.total_claims}")
print(f"Certified: {result.certified_count}")
print(f"Pending: {result.pending_review_count}")

for item in result.results:
    print(f"  {item.claim[:50]}... -> {item.verdict}")
```

#### Async Verification

```python
from truthlayer import TruthLayer
import asyncio

client = TruthLayer(api_key="tl_sk_...")

async def verify_complex_claim():
    # Submit for async verification
    verification = client.verify_async(
        claim="Complex claim requiring expert review",
        domain="pharma",
        timeout_hours=48  # Max wait time for expert review
    )
    
    verification_id = verification.verification_id
    print(f"Verification ID: {verification_id}")
    
    # Poll for status
    while True:
        status = client.get_verification_status(verification_id)
        
        if status.status == "completed":
            print(f"Completed! Certificate: {status.certificate_id}")
            break
        elif status.status == "failed":
            print(f"Failed: {status.error}")
            break
        else:
            print(f"Status: {status.status}, waiting...")
            await asyncio.sleep(30)

asyncio.run(verify_complex_claim())
```

#### Verify Certificate

```python
from truthlayer import TruthLayer

client = TruthLayer(api_key="tl_sk_...")

# Get certificate details
certificate = client.certificates.get("TL-PHARMA-20240118-ABC123")

print(f"Claim: {certificate.claim_text}")
print(f"Verdict: {certificate.verdict}")
print(f"Confidence: {certificate.confidence_score:.2%}")
print(f"Issued: {certificate.issued_at}")
print(f"Expires: {certificate.expires_at}")

# Verify cryptographic proof
verification = client.proofs.verify("TL-PHARMA-20240118-ABC123")
print(f"Proof Valid: {verification.is_valid}")
```

#### Error Handling

```python
from truthlayer import TruthLayer
from truthlayer.errors import (
    TruthLayerError,
    AuthenticationError,
    RateLimitError,
    ValidationError,
    APIError
)

try:
    result = client.certify(claim="Test claim", domain="pharma")
except ValidationError as e:
    print(f"Invalid request: {e}")
except AuthenticationError as e:
    print(f"Check your API key: {e}")
except RateLimitError as e:
    print(f"Rate limited. Retry after: {e.retry_after}")
except APIError as e:
    print(f"API error: {e}")
except TruthLayerError as e:
    print(f"Error: {e}")
```

#### Webhook Verification

```python
from truthlayer import TruthLayer
from truthlayer.webhooks import Webhook

client = TruthLayer(api_key="tl_sk_...")

# Verify webhook signature
webhook = Webhook(
    secret="whsec_your_webhook_secret"
)

event = webhook.verify(
    payload=request.body,
    signature=request.headers["TruthLayer-Signature"]
)

if event.type == "certificate.created":
    certificate_id = event.data.certificate_id
    print(f"New certificate: {certificate_id}")
elif event.type == "verification.completed":
    verification_id = event.data.verification_id
    print(f"Verification complete: {verification_id}")
```

#### Usage Tracking

```python
from truthlayer import TruthLayer

client = TruthLayer(api_key="tl_sk_...")

# Get current usage
usage = client.usage.current()
print(f"Requests this month: {usage.requests}")
print(f"Remaining: {usage.remaining}")
print(f"Reset date: {usage.reset_at}")

# Get usage history
history = client.usage.history(
    start_date="2024-01-01",
    end_date="2024-01-31"
)

for day in history.daily:
    print(f"{day.date}: {day.requests} requests")
```

---

### 4.2 Node.js SDK

#### Installation

```bash
npm install truthlayer
```

#### Initialization

```javascript
import TruthLayer from 'truthlayer';

const client = new TruthLayer({
  apiKey: 'tl_sk_your_key_here',
  environment: 'production', // or 'sandbox'
  timeout: 30000 // 30 seconds
});
```

#### Basic Usage

```javascript
// Single certification
const result = await client.certify({
  claim: 'Ibuprofen maximum daily dose is 3200mg for adults',
  domain: 'pharma'
});

console.log(`Verdict: ${result.verdict}`);
console.log(`Certificate: ${result.certificateId}`);
console.log(`Confidence: ${(result.confidence * 100).toFixed(1)}%`);

// Batch certification
const batchResult = await client.certifyBatch({
  claims: [
    { claim: 'Aspirin is a blood thinner' },
    { claim: 'Metformin treats type 2 diabetes' }
  ],
  domain: 'pharma'
});

console.log(`Certified: ${batchResult.certifiedCount}`);
console.log(`Pending: ${batchResult.pendingReviewCount}`);
```

---

### 4.3 Go SDK

#### Installation

```bash
go get github.com/truthlayer/truthlayer-go
```

#### Initialization

```go
import "github.com/truthlayer/truthlayer-go"

client := truthlayer.NewClient(
    "tl_sk_your_key_here",
    truthlayer.WithEnvironment("production"),
    truthlayer.WithTimeout(30 * time.Second),
)
```

#### Usage

```go
// Single certification
result, err := client.Certify(context.Background(), &truthlayer.CertifyRequest{
    Claim: "Ibuprofen maximum daily dose is 3200mg for adults",
    Domain: "pharma",
})

if err != nil {
    log.Fatal(err)
}

fmt.Printf("Verdict: %s\n", result.Verdict)
fmt.Printf("Certificate: %s\n", result.CertificateID)
```

---

### 4.4 Ruby SDK

#### Installation

```bash
gem install truthlayer
```

#### Usage

```ruby
require 'truthlayer'

client = TruthLayer::Client.new(api_key: 'tl_sk_your_key_here')

result = client.certify(
  claim: ' dose is 320Ibuprofen maximum daily0mg for adults',
  domain: 'pharma'
)

puts "Verdict: #{result.verdict}"
puts "Certificate: #{result.certificate_id}"
```

---

## 5. API Reference

### Base URL

```
https://api.truthlayer.com/v1
```

### Endpoints

#### POST /certify

Certify a single claim.

```json
// Request
{
  "claim": "Ibuprofen maximum daily dose is 3200mg for adults",
  "domain": "pharma",
  "context": {
    "patient_age": "adult"
  }
}

// Response
{
  "certificate_id": "TL-PHARMA-20240118-ABC123",
  "verdict": "certified",
  "confidence": 0.95,
  "entity_grounding": 0.98,
  "relation_preservation": 0.96,
  "evidence": [...],
  "risk_level": "low",
  "proof_hash": "a1b2c3d4e5f6..."
}
```

#### POST /certify/batch

Process multiple claims.

```json
// Request
{
  "claims": [
    {"claim": "Claim 1"},
    {"claim": "Claim 2"}
  ],
  "domain": "pharma"
}

// Response
{
  "batch_id": "BATCH-20240118-ABC123",
  "total_claims": 2,
  "certified_count": 1,
  "pending_review_count": 1,
  "results": [...]
}
```

#### GET /certificates/{id}

Retrieve certificate details.

#### POST /proofs/verify

Verify certificate proof.

#### POST /verify/async

Submit for async verification.

#### GET /verify/async/status/{id}

Check async verification status.

---

## 6. Certification Workflow

### Automatic Flow

```
Claim Submission → Evidence Retrieval → HalluGraph Analysis → Confidence Scoring → Certificate
```

### Expert Review Flow

```
Claim Submission → Evidence Retrieval → HalluGraph Analysis → Confidence < Threshold → Expert Review → Certificate
```

### HalluGraph Metrics

- **Entity Grounding (EG)**: % of claim entities found in evidence
- **Relation Preservation (RP)**: % of logical relationships preserved

### Confidence Score

Combined score: `(Similarity × 0.4) + (EG × 0.3) + (RP × 0.3)`

---

## 7. Webhooks

### Setting Up Webhooks

1. Go to Dashboard → Webhooks
2. Click **Add Endpoint**
3. Enter your endpoint URL
4. Select events to subscribe to
5. Copy the webhook secret

### Webhook Events

| Event | Description |
|-------|-------------|
| `certificate.created` | New certificate issued |
| `certificate.expired` | Certificate expired |
| `verification.completed` | Async verification done |
| `verification.failed` | Verification failed |
| `expert_review.completed` | Expert review finished |
| `usage.limit_reached` | Usage limit warning |

### Verifying Webhooks

```python
from truthlayer.webhooks import Webhook

webhook = Webhook(secret="whsec_your_secret")

event = webhook.verify(
    payload=request.body,
    signature=request.headers["TruthLayer-Signature"],
    timestamp=request.headers["TruthLayer-Timestamp"]
)

if event.is_valid:
    handle_event(event)
```

---

## 8. Billing & Usage

### Pricing Plans

| Plan | Price | Requests/mo | Features |
|------|-------|-------------|----------|
| Free | $0 | 1,000 | Basic certification |
| Starter | $49 | 10,000 | + Batch processing |
| Pro | $199 | 100,000 | + Async workflows |
| Enterprise | Custom | Custom | + Dedicated support |

### Usage Tracking

```python
usage = client.usage.current()

print(f"Current period: {usage.period}")
print(f"Requests used: {usage.requests}")
print(f"Requests remaining: {usage.remaining}")
print(f"Reset date: {usage.reset_at}")
```

### Webhook Notifications

Subscribe to `usage.limit_reached` event to get notified before hitting limits.

---

## 9. Best Practices

### Security

```python
# Store API key securely
import os
api_key = os.environ.get("TRUTHLAYER_API_KEY")

# Never log API keys
# Never expose in client-side code
# Use restricted keys when possible
```

### Error Handling

```python
from truthlayer.errors import RateLimitError

try:
    result = client.certify(claim=claim, domain=domain)
except RateLimitError as e:
    # Implement backoff
    import time
    time.sleep(e.retry_after)
    # Retry
```

### Idempotency

```python
# Use idempotency keys for critical operations
result = client.certify(
    claim=claim,
    domain=domain,
    idempotency_key="unique-request-id"  # Your unique key
)
```

---

## 10. Architecture

```
┌─────────────────────────────────────────────────────────────┐
│                     TruthLayer Cloud                         │
│                                                              │
│   ┌─────────────────────────────────────────────────────┐   │
│   │                   API Gateway                        │   │
│   │  • Authentication  • Rate Limiting  • Routing       │   │
│   └─────────────────────────────────────────────────────┘   │
│                           │                                  │
│         ┌─────────────────┼─────────────────┐               │
│         ▼                 ▼                 ▼               │
│   ┌──────────┐     ┌──────────┐     ┌──────────────┐       │
│   │Certific. │     │  Async   │     │  Expert      │       │
│   │ Service  │     │ Service  │     │  Review      │       │
│   └──────────┘     └──────────┘     │  Service     │       │
│                           │         └──────────────┘       │
│                           │                │                │
│         ┌─────────────────┴────────────────┘                │
│         ▼                                                  │
│   ┌──────────────────────────────────────────────┐         │
│   │            Verification Engine                 │         │
│   │  • HalluGraph  • Semantic Search  • Confidence│         │
│   └──────────────────────────────────────────────┘         │
│                           │                                  │
│         ┌─────────────────┴────────────────┐                │
│         ▼                                  ▼                │
│   ┌──────────┐                     ┌──────────────┐         │
│   │PostgreSQL│                     │   Redis      │         │
│   │+pgvector │                     │   Cache      │         │
│   └──────────┘                     └──────────────┘         │
│                                                              │
└─────────────────────────────────────────────────────────────┘
```

---

## 11. Troubleshooting

### Common Issues

| Issue | Solution |
|-------|----------|
| 401 Unauthorized | Check API key format and validity |
| 429 Rate Limited | Implement backoff or upgrade plan |
| No evidence found | Ensure claim references known entities |
| Certificate expired | Re-verify the claim |

### Debug Mode

```python
client = TruthLayer(
    api_key="tl_sk_...",
    debug=True  # Enables detailed logging
)
```

### Support

- Documentation: https://docs.truthlayer.com
- Dashboard: https://dashboard.truthlayer.com
- Support: support@truthlayer.com

---

**Last Updated:** January 2024  
**Version:** 1.0.0
