# TruthLayer API - Complete Developer Documentation

## Table of Contents
1. [Quick Start](#quick-start)
2. [Authentication](#authentication)
3. [API Endpoints](#api-endpoints)
4. [Integration Examples](#integration-examples)
5. [Error Handling](#error-handling)
6. [Rate Limiting](#rate-limiting)
7. [Webhooks](#webhooks)
8. [Best Practices](#best-practices)
9. [SDKs & Libraries](#sdks--libraries)

---

## Quick Start

### Prerequisites
- API Key (contact TruthLayer team or use demo key)
- HTTP client (requests, httpx, fetch, axios, etc.)
- JSON parsing capability

### Base URL
```
Production: https://api.truthlayer.io
Development: http://localhost:8000
```

### 30-Second Integration

```python
import httpx

response = httpx.post(
    "http://localhost:8000/v1/certify",
    json={
        "claim": "Ibuprofen maximum dose is 3200mg for adults",
        "domain": "pharma"
    },
    headers={"X-API-Key": "your-api-key-here"}
)

result = response.json()
print(f"Verdict: {result['verdict']}")
print(f"Certificate: {result.get('certificate_id')}")
```

That's it! Your API is verified and ready to use.

---

## Authentication

### API Key Authentication

TruthLayer uses API keys for authentication. Include your API key in the `X-API-Key` header with every request.

#### Headers
```http
POST /v1/certify HTTP/1.1
Host: api.truthlayer.io
Content-Type: application/json
X-API-Key: your-api-key-here
```

#### Getting Your API Key

**For Development**:
Contact the TruthLayer team or use the demo key:
```
truthlayer_dev_key_2024
```

**For Production**:
1. Sign up for a TruthLayer account (customer portal coming soon)
2. Generate an API key in your dashboard
3. Use the generated API key in your requests

#### API Key Security

- **Never commit API keys to version control**
- **Store in environment variables**: `TRUTHLAYER_API_KEY=your-key`
- **Rotate keys regularly** (coming in customer portal)
- **Use different keys for development, staging, production**

```bash
# Environment variable example
export TRUTHLAYER_API_KEY="your-api-key-here"

# Python
import os
api_key = os.environ.get("TRUTHLAYER_API_KEY")

# JavaScript (Node.js)
const apiKey = process.env.TRUTHLAYER_API_KEY;
```

---

## API Endpoints

### POST /v1/certify

Verify an AI-generated claim and generate a certificate.

#### Request
```json
{
  "claim": "Ibuprofen maximum dose is 3200mg for adults",
  "domain": "pharma",
  "context": {
    "model_name": "gpt-4",
    "model_version": "1.0",
    "user_id": "user-123"
  }
}
```

**Parameters:**
| Field | Type | Required | Description |
|--------|--------|-----------|-------------|
| `claim` | string | Yes | The claim to verify (max 10,000 chars) |
| `domain` | string | Yes | Domain category: "pharma", "legal", "financial", etc. |
| `context` | object | No | Additional metadata for audit trail |

#### Response (Success - Certified)
```json
{
  "verdict": "certified",
  "confidence": 0.95,
  "entity_grounding": 0.98,
  "relation_preservation": 1.0,
  "risk_level": "low",
  "evidence": [
    {
      "fact_id": "FDA-12345",
      "statement": "Ibuprofen 3200 mg is the maximum recommended daily dose...",
      "similarity": 0.92,
      "source": "openFDA/drug/label",
      "source_version": "v0.1.0"
    }
  ],
  "certificate_id": "TL-PHARMA-20240120-ABC123",
  "proof_hash": "sha256:a3f5b2c1d4e8f6a9c8d7e5b9f0a8e4d8c8b4",
  "requires_expert": false,
  "issued_at": "2024-01-20T14:30:00Z",
  "expires_at": "2025-01-20T14:30:00Z"
}
```

#### Response (Pending Expert Review)
```json
{
  "verdict": "pending_review",
  "confidence": 0.65,
  "entity_grounding": 0.85,
  "relation_preservation": 0.90,
  "risk_level": "medium",
  "evidence": [...],
  "review_id": "uuid-review-id-123",
  "requires_expert": true,
  "rejection_reasons": [
    "Confidence below threshold (0.65 < 0.70)",
    "Complex medical claim requires expert review"
  ]
}
```

#### Response (Rejected)
```json
{
  "verdict": "rejected",
  "confidence": 0.30,
  "entity_grounding": 0.40,
  "relation_preservation": 0.50,
  "risk_level": "high",
  "evidence": [],
  "rejection_reasons": [
    "No authoritative evidence found",
    "Entity grounding too low (0.40 < 0.95)",
    "Claim contains unverified substances"
  ],
  "requires_expert": false
}
```

#### cURL Example
```bash
curl -X POST https://api.truthlayer.io/v1/certify \
  -H "Content-Type: application/json" \
  -H "X-API-Key: your-api-key-here" \
  -d '{
    "claim": "Ibuprofen maximum dose is 3200mg for adults",
    "domain": "pharma"
  }'
```

---

### GET /v1/certificates/{id}

Retrieve a certificate by ID.

#### Request
```http
GET /v1/certificates/TL-PHARMA-20240120-ABC123 HTTP/1.1
Host: api.truthlayer.io
X-API-Key: your-api-key-here
```

#### Response
```json
{
  "id": "TL-PHARMA-20240120-ABC123",
  "claim_text": "Ibuprofen maximum dose is 3200mg for adults",
  "claim_hash": "sha256:abc123...",
  "verdict": "certified",
  "domain": "pharma",
  "confidence_score": 0.95,
  "entity_grounding": 0.98,
  "relation_preservation": 1.0,
  "risk_level": "low",
  "evidence": [...],
  "facts_used": ["FDA-12345", "FDA-67890"],
  "dataset_versions": ["v0.1.0"],
  "validation_results": {...},
  "expert_verdict": null,
  "proof_hash": "sha256:a3f5...",
  "certificate_data": {...},
  "issued_at": "2024-01-20T14:30:00Z",
  "expires_at": "2025-01-20T14:30:00Z",
  "revoked_at": null,
  "customer_id": "cust-001"
}
```

#### cURL Example
```bash
curl -X GET https://api.truthlayer.io/v1/certificates/TL-PHARMA-20240120-ABC123 \
  -H "X-API-Key: your-api-key-here"
```

---

### GET /v1/proofs/{id}

Verify a certificate's proof hash. Used to prove authenticity in legal/audit contexts.

#### Request
```http
GET /v1/proofs/TL-PHARMA-20240120-ABC123 HTTP/1.1
Host: api.truthlayer.io
X-API-Key: your-api-key-here
```

#### Response (Valid)
```json
{
  "valid": true,
  "certificate_id": "TL-PHARMA-20240120-ABC123",
  "issued_at": "2024-01-20T14:30:00Z",
  "expires_at": "2025-01-20T14:30:00Z",
  "proof_hash": "sha256:a3f5b2c1d4e8f6a9c8d7e5b9f0a8e4d8c8b4"
}
```

#### Response (Invalid)
```json
{
  "valid": false,
  "reason": "Proof hash mismatch - certificate may be tampered"
}
```

#### Response (Expired)
```json
{
  "valid": false,
  "reason": "Certificate expired",
  "expired_at": "2025-01-20T14:30:00Z"
}
```

**Use Case: Legal Defense**
```python
# In a lawsuit or regulatory hearing
certificate_id = "TL-PHARMA-20240120-ABC123"

# Call verification endpoint
verification = await verify_certificate(certificate_id)

if verification["valid"]:
    # Certificate is authentic and not tampered
    present_in_court(
        "This AI output is cryptographically verified",
        verification["proof_hash"]
    )
else:
    # Something is wrong
    handle_issue(verification["reason"])
```

---

### GET /v1/health

Health check endpoint. Does not require authentication.

#### Response
```json
{
  "status": "healthy",
  "version": "1.0.0",
  "database": "connected",
  "timestamp": "2024-01-20T14:30:00Z"
}
```

#### cURL Example
```bash
curl https://api.truthlayer.io/v1/health
```

---

### POST /v1/verify/async (Optional)

Submit a claim for asynchronous verification with human-in-the-loop review.

**Note**: This endpoint is optional. Most users should use `/v1/certify` for synchronous verification.

#### Request
```json
{
  "claim": "Complex multi-drug interaction requires expert review",
  "domain": "pharma",
  "timeout_hours": 24,
  "priority": "high"
}
```

#### Response (Immediate)
```json
{
  "workflow_id": "verify-abc123-def456",
  "status": "started",
  "message": "Verification workflow started asynchronously",
  "estimated_completion": "2024-01-21T14:30:00Z"
}
```

#### Check Status
```http
GET /v1/verify/async/verify-abc123-def456 HTTP/1.1
Host: api.truthlayer.io
X-API-Key: your-api-key-here
```

```json
{
  "workflow_id": "verify-abc123-def456",
  "status": "pending_review",
  "expert_submitted": true,
  "created_at": "2024-01-20T14:30:00Z"
}
```

---

### GET /v1/audit/stats

Get aggregate audit statistics for your account.

#### Response
```json
{
  "total_logs": 1250,
  "total_certificates": 210,
  "expert_reviews_completed": 45,
  "avg_response_time_ms": 145,
  "verdict_distribution": {
    "certified": 180,
    "rejected": 20,
    "pending_review": 10
  },
  "this_month": {
    "certifications": 500,
    "expert_reviews": 25,
    "timestamp": "2024-01-20T00:00:00Z"
  }
}
```

---

### GET /v1/audit/logs

Query audit logs with filtering.

#### Request
```http
GET /v1/audit/logs?certificate_id=TL-PHARMA-...&limit=10 HTTP/1.1
Host: api.truthlayer.io
X-API-Key: your-api-key-here
```

#### Query Parameters
| Parameter | Type | Description |
|-----------|--------|-------------|
| `certificate_id` | string | Filter by certificate ID |
| `action` | string | Filter by action: "created", "verified", "expired", "revoked" |
| `limit` | integer | Max records to return (default: 100) |
| `offset` | integer | Pagination offset |

#### Response
```json
{
  "total": 1250,
  "logs": [
    {
      "id": "uuid-123",
      "certificate_id": "TL-PHARMA-20240120-ABC123",
      "action": "verified",
      "actor": "system",
      "details": {"confidence": 0.95},
      "ip_address": "192.168.1.100",
      "user_agent": "TruthLayer-Client/1.0",
      "timestamp": "2024-01-20T14:30:00Z"
    }
  ]
}
```

---

## Integration Examples

### Python (httpx)

```python
import httpx
import os
from typing import Dict, Any
from datetime import datetime

class TruthLayerClient:
    """TruthLayer API client"""
    
    def __init__(self, api_key: str = None, base_url: str = None):
        self.api_key = api_key or os.environ.get("TRUTHLAYER_API_KEY")
        self.base_url = base_url or "https://api.truthlayer.io"
        self.client = httpx.AsyncClient(
            base_url=self.base_url,
            headers={"X-API-Key": self.api_key},
            timeout=30.0
        )
    
    async def certify(self, claim: str, domain: str = "pharma") -> Dict[str, Any]:
        """Verify a claim"""
        response = await self.client.post(
            "/v1/certify",
            json={"claim": claim, "domain": domain}
        )
        response.raise_for_status()
        return response.json()
    
    async def get_certificate(self, certificate_id: str) -> Dict[str, Any]:
        """Get certificate details"""
        response = await self.client.get(f"/v1/certificates/{certificate_id}")
        response.raise_for_status()
        return response.json()
    
    async def verify_proof(self, certificate_id: str) -> Dict[str, Any]:
        """Verify certificate proof"""
        response = await self.client.get(f"/v1/proofs/{certificate_id}")
        response.raise_for_status()
        return response.json()


# Usage example
async def main():
    client = TruthLayerClient()
    
    # Verify AI-generated answer
    claim = "Ibuprofen maximum dose is 3200mg for adults"
    result = await client.certify(claim)
    
    if result["verdict"] == "certified":
        print(f"✅ {claim}")
        print(f"Certificate: {result['certificate_id']}")
        print(f"Proof Hash: {result['proof_hash']}")
    else:
        print(f"⚠️ {claim}")
        print(f"Verdict: {result['verdict']}")
        print(f"Reasons: {result.get('rejection_reasons', [])}")
    
    # Verify proof later
    if result.get("certificate_id"):
        verification = await client.verify_proof(result["certificate_id"])
        print(f"Proof Valid: {verification['valid']}")


if __name__ == "__main__":
    import asyncio
    asyncio.run(main())
```

### JavaScript (Node.js + axios)

```javascript
const axios = require('axios');

class TruthLayerClient {
  constructor(apiKey = null, baseUrl = null) {
    this.apiKey = apiKey || process.env.TRUTHLAYER_API_KEY;
    this.baseUrl = baseUrl || 'https://api.truthlayer.io';
    this.client = axios.create({
      baseURL: this.baseUrl,
      headers: {
        'X-API-Key': this.apiKey,
        'Content-Type': 'application/json'
      },
      timeout: 30000
    });
  }

  async certify(claim, domain = 'pharma') {
    const response = await this.client.post('/v1/certify', {
      claim,
      domain
    });
    return response.data;
  }

  async getCertificate(certificateId) {
    const response = await this.client.get(`/v1/certificates/${certificateId}`);
    return response.data;
  }

  async verifyProof(certificateId) {
    const response = await this.client.get(`/v1/proofs/${certificateId}`);
    return response.data;
  }
}

// Usage example
async function main() {
  const client = new TruthLayerClient();
  
  const claim = 'Ibuprofen maximum dose is 3200mg for adults';
  const result = await client.certify(claim);
  
  if (result.verdict === 'certified') {
    console.log(`✅ ${claim}`);
    console.log(`Certificate: ${result.certificate_id}`);
    console.log(`Proof Hash: ${result.proof_hash}`);
  } else {
    console.log(`⚠️ ${claim}`);
    console.log(`Verdict: ${result.verdict}`);
    console.log(`Reasons: ${result.rejection_reasons || []}`);
  }
}

main().catch(console.error);
```

### JavaScript (TypeScript)

```typescript
interface TruthLayerConfig {
  apiKey?: string;
  baseUrl?: string;
}

interface CertifyRequest {
  claim: string;
  domain: string;
  context?: Record<string, unknown>;
}

interface CertificationResult {
  verdict: 'certified' | 'rejected' | 'pending_review';
  confidence: number;
  entity_grounding: number;
  relation_preservation: number;
  risk_level: 'low' | 'medium' | 'high';
  evidence: Array<Record<string, unknown>>;
  certificate_id?: string;
  proof_hash?: string;
  requires_expert: boolean;
  rejection_reasons?: string[];
  review_id?: string;
}

class TruthLayerClient {
  private apiKey: string;
  private baseUrl: string;
  private client: any; // AxiosInstance

  constructor(config: TruthLayerConfig = {}) {
    this.apiKey = config.apiKey || process.env.TRUTHLAYER_API_KEY!;
    this.baseUrl = config.baseUrl || 'https://api.truthlayer.io';
    
    this.client = axios.create({
      baseURL: this.baseUrl,
      headers: {
        'X-API-Key': this.apiKey,
        'Content-Type': 'application/json'
      },
      timeout: 30000
    });
  }

  async certify(request: CertifyRequest): Promise<CertificationResult> {
    const response = await this.client.post('/v1/certify', request);
    return response.data as CertificationResult;
  }

  async getCertificate(certificateId: string) {
    const response = await this.client.get(`/v1/certificates/${certificateId}`);
    return response.data;
  }

  async verifyProof(certificateId: string) {
    const response = await this.client.get(`/v1/proofs/${certificateId}`);
    return response.data;
  }
}

// Usage
const client = new TruthLayerClient();

async function verifyAIClaim(aiAnswer: string): Promise<void> {
  const result = await client.certify({
    claim: aiAnswer,
    domain: 'pharma'
  });
  
  if (result.verdict === 'certified') {
    console.log(`✅ FDA Verified: ${aiAnswer}`);
    console.log(`Certificate ID: ${result.certificate_id}`);
    console.log(`Proof Hash: ${result.proof_hash}`);
    
    // Store for legal defense
    await storeCertificate(result);
  } else {
    console.log(`⚠️ Not Verified: ${aiAnswer}`);
    console.log(`Verdict: ${result.verdict}`);
  }
}

verifyAIClaim('Ibuprofen max dose is 3200mg').catch(console.error);
```

### Go (Golang)

```go
package main

import (
	"bytes"
	"encoding/json"
	"fmt"
	"io"
	"net/http"
	"os"
	"time"
)

type TruthLayerClient struct {
	apiKey  string
	baseURL string
	client  *http.Client
}

type CertifyRequest struct {
	Claim   string                 `json:"claim"`
	Domain   string                 `json:"domain"`
	Context  map[string]interface{} `json:"context,omitempty"`
}

type CertificationResult struct {
	Verdict             string  `json:"verdict"`
	Confidence         float64 `json:"confidence"`
	EntityGrounding    float64 `json:"entity_grounding"`
	RelationPreservation float64 `json:"relation_preservation"`
	RiskLevel          string  `json:"risk_level"`
	Evidence           []map[string]interface{} `json:"evidence"`
	CertificateID      string  `json:"certificate_id,omitempty"`
	ProofHash          string  `json:"proof_hash,omitempty"`
	RequiresExpert     bool    `json:"requires_expert"`
	RejectionReasons   []string `json:"rejection_reasons,omitempty"`
	ReviewID           string  `json:"review_id,omitempty"`
}

func NewTruthLayerClient(apiKey string) *TruthLayerClient {
	return &TruthLayerClient{
		apiKey:  apiKey,
		baseURL: "https://api.truthlayer.io",
		client:  &http.Client{
			Timeout: 30 * time.Second,
		},
	}
}

func (c *TruthLayerClient) certify(claim, domain string) (*CertificationResult, error) {
	reqBody := CertifyRequest{
		Claim: claim,
		Domain: domain,
	}

	jsonData, err := json.Marshal(reqBody)
	if err != nil {
		return nil, err
	}

	req, err := http.NewRequest("POST", c.baseURL+"/v1/certify", bytes.NewBuffer(jsonData))
	if err != nil {
		return nil, err
	}

	req.Header.Set("Content-Type", "application/json")
	req.Header.Set("X-API-Key", c.apiKey)

	resp, err := c.client.Do(req)
	if err != nil {
		return nil, err
	}
	defer resp.Body.Close()

	var result CertificationResult
	err = json.NewDecoder(resp.Body).Decode(&result)
	return &result, err
}

func main() {
	apiKey := os.Getenv("TRUTHLAYER_API_KEY")
	if apiKey == "" {
		fmt.Println("TRUTHLAYER_API_KEY environment variable required")
		return
	}

	client := NewTruthLayerClient(apiKey)
	claim := "Ibuprofen maximum dose is 3200mg for adults"

	result, err := client.certify(claim, "pharma")
	if err != nil {
		fmt.Printf("Error: %v\n", err)
		return
	}

	if result.Verdict == "certified" {
		fmt.Printf("✅ %s\n", claim)
		fmt.Printf("Certificate: %s\n", result.CertificateID)
		fmt.Printf("Proof: %s\n", result.ProofHash)
	} else {
		fmt.Printf("⚠️ %s\n", claim)
		fmt.Printf("Verdict: %s\n", result.Verdict)
	}
}
```

### cURL (Testing)

```bash
#!/bin/bash

API_KEY="your-api-key-here"
BASE_URL="https://api.truthlayer.io"

# Verify a claim
echo "Testing claim verification..."
curl -X POST $BASE_URL/v1/certify \
  -H "Content-Type: application/json" \
  -H "X-API-Key: $API_KEY" \
  -d '{
    "claim": "Ibuprofen maximum dose is 3200mg for adults",
    "domain": "pharma"
  }' \
  | jq '.'

# Get certificate
echo "Retrieving certificate..."
CERT_ID="TL-PHARMA-20240120-ABC123"
curl -X GET "$BASE_URL/v1/certificates/$CERT_ID" \
  -H "X-API-Key: $API_KEY" \
  | jq '.'

# Verify proof
echo "Verifying proof..."
curl -X GET "$BASE_URL/v1/proofs/$CERT_ID" \
  -H "X-API-Key: $API_KEY" \
  | jq '.valid'
```

---

## Error Handling

### HTTP Status Codes

| Code | Meaning | Action |
|-------|-----------|--------|
| 200 | Success | Process response |
| 400 | Bad Request | Check request format |
| 401 | Unauthorized | Verify API key is correct |
| 429 | Rate Limit Exceeded | Wait before retrying |
| 500 | Internal Server Error | Contact support |

### Error Response Format

```json
{
  "error": {
    "code": "INVALID_CLAIM_LENGTH",
    "message": "Claim must be between 1 and 10,000 characters",
    "details": {
      "actual_length": 15000,
      "max_length": 10000
    }
  }
}
```

### Common Error Codes

| Code | Description | Resolution |
|------|-------------|------------|
| `INVALID_CLAIM_LENGTH` | Claim too short/long | Ensure claim is 1-10,000 chars |
| `MISSING_API_KEY` | No API key provided | Include `X-API-Key` header |
| `INVALID_API_KEY` | API key not recognized | Verify API key is correct |
| `RATE_LIMIT_EXCEEDED` | Too many requests | Implement backoff retry |
| `INVALID_DOMAIN` | Domain not supported | Use valid domain: "pharma", "legal", etc. |
| `CERTIFICATE_NOT_FOUND` | Certificate ID doesn't exist | Verify ID is correct |
| `CERTIFICATE_EXPIRED` | Certificate has expired | Re-certify the claim |

### Retry Strategy (Exponential Backoff)

```python
import time
import httpx

def certify_with_retry(client, claim: str, max_retries: int = 3) -> dict:
    """Certify with exponential backoff on rate limiting"""
    for attempt in range(max_retries):
        try:
            response = client.post(
                "/v1/certify",
                json={"claim": claim, "domain": "pharma"},
                timeout=30.0
            )
            response.raise_for_status()
            return response.json()
        
        except httpx.HTTPStatusError as e:
            if e.response.status_code == 429:
                # Rate limit - wait and retry
                wait_time = 2 ** attempt  # 2s, 4s, 8s
                print(f"Rate limited. Waiting {wait_time}s...")
                time.sleep(wait_time)
                continue
            else:
                raise
        
        except (httpx.TimeoutException, httpx.ConnectError) as e:
            if attempt == max_retries - 1:
                raise
    
    raise Exception("Max retries exceeded")
```

---

## Rate Limiting

### Rate Limits

The TruthLayer API implements rate limiting to ensure fair usage and system stability.

| Tier | Requests per Minute | Requests per Hour |
|-------|-------------------|------------------|
| Starter | 60 | 3,600 |
| Growth | 120 | 7,200 |
| Enterprise | 600 | 36,000 |

**Note**: Rate limits are applied per API key.

### Rate Limit Headers

All API responses include rate limit information in headers:

```
X-RateLimit-Limit: 60
X-RateLimit-Remaining: 59
X-RateLimit-Reset: 1705744400
X-RateLimit-Reset-After: 59
```

### Handling Rate Limits

```python
import httpx

def get_remaining_requests(response: httpx.Response) -> int:
    """Extract remaining requests from response headers"""
    return int(response.headers.get("X-RateLimit-Remaining", 0))

def should_back_off(response: httpx.Response) -> bool:
    """Check if rate limit is exceeded"""
    return response.status_code == 429 or get_remaining_requests(response) == 0

async def certify_with_backoff(client, claim: str):
    """Certify with automatic backoff"""
    response = await client.post("/v1/certify", json={"claim": claim})
    
    if should_back_off(response):
        # Get reset time
        reset_time = int(response.headers.get("X-RateLimit-Reset"))
        reset_after = int(response.headers.get("X-RateLimit-Reset-After", 60))
        
        print(f"Rate limit hit. Reset in {reset_after} seconds")
        
        # Wait until reset
        import time
        time.sleep(reset_after)
        
        # Retry after reset
        response = await client.post("/v1/certify", json={"claim": claim})
    
    return response.json()
```

---

## Webhooks

### Webhook Configuration

TruthLayer supports webhooks for real-time notifications about:
- Expert review completions
- Certificate expiration
- Certificate revocations

**Note**: Webhooks are coming in a future update. Contact us to enable webhooks for your account.

### Webhook Event Types

```json
{
  "event": "expert_review_completed",
  "timestamp": "2024-01-20T14:30:00Z",
  "data": {
    "review_id": "uuid-123",
    "certificate_id": "TL-PHARMA-20240120-ABC123",
    "verdict": "approved",
    "expert_notes": "Verified against FDA data",
    "reviewed_by": "expert-456",
    "reviewed_at": "2024-01-20T15:00:00Z"
  }
}
```

### Webhook Security

1. **Verify signatures**: Each webhook includes an HMAC signature
2. **Retry logic**: Implement exponential backoff
3. **Idempotency**: Process duplicate events safely

```python
import hmac
import hashlib

def verify_webhook_signature(payload: bytes, signature: str, secret: str) -> bool:
    """Verify webhook signature"""
    expected_signature = hmac.new(
        secret.encode(),
        payload,
        hashlib.sha256
    ).hexdigest()
    return hmac.compare_digest(expected_signature, signature.encode())

# Example webhook handler
@app.post("/webhook/truthlayer")
async def webhook_handler(request: Request):
    payload = await request.body()
    signature = request.headers.get("X-TruthLayer-Signature")
    
    # Verify signature
    if not verify_webhook_signature(payload, signature, WEBHOOK_SECRET):
        raise HTTPException(status_code=401, detail="Invalid signature")
    
    # Process webhook
    event = json.loads(payload)
    
    if event["event"] == "expert_review_completed":
        await handle_expert_review(event["data"])
    
    return {"status": "received"}
```

---

## Best Practices

### 1. Store Certificates Locally

```python
# Store certificate for later verification
import json

def store_certificate_locally(result: dict, claim: str):
    """Store certificate for audit/legal purposes"""
    data = {
        "claim": claim,
        "certificate_id": result["certificate_id"],
        "proof_hash": result["proof_hash"],
        "verdict": result["verdict"],
        "confidence": result["confidence"],
        "evidence": result["evidence"],
        "verified_at": datetime.utcnow().isoformat(),
        "expires_at": result["expires_at"]
    }
    
    # Save to database/file
    with open("certificates.jsonl", "a") as f:
        f.write(json.dumps(data) + "\n")
```

### 2. Display Verified Claims to Users

```python
def show_verified_claim(claim: str, result: dict):
    """Display claim with verification badge"""
    if result["verdict"] == "certified":
        # Show FDA Verified badge
        display_text = f"""
        {claim}
        
        ✅ FDA Verified
        Confidence: {result['confidence']:.0%}
        Certificate: {result['certificate_id']}
        """
        
        # Color-coded in terminal
        print("\033[92m" + display_text + "\033[0m")
    
    elif result["verdict"] == "pending_review":
        display_text = f"""
        {claim}
        
        ⏳ Pending Expert Review
        Review ID: {result['review_id']}
        """
        print("\033[93m" + display_text + "\033[0m")
    
    else:  # rejected
        display_text = f"""
        {claim}
        
        ⚠️ Not Verified
        Reasons: {', '.join(result.get('rejection_reasons', []))}
        """
        print("\033[91m" + display_text + "\033[0m")
```

### 3. Batch Certification

```python
import asyncio
from typing import List

async def certify_claims_batch(client, claims: List[str]) -> List[dict]:
    """Certify multiple claims concurrently"""
    tasks = [client.certify(claim) for claim in claims]
    results = await asyncio.gather(*tasks, return_exceptions=True)
    
    certified_count = sum(1 for r in results if r["verdict"] == "certified")
    print(f"Certified {certified_count}/{len(claims)} claims")
    
    return results

# Usage
claims = [
    "Ibuprofen 200mg for mild pain",
    "Aspirin 325mg for fever",
    "Acetaminophen 650mg for headache"
]

results = await certify_claims_batch(client, claims)
```

### 4. Caching Certificates

```python
import redis
import json

CACHE_TTL = 3600  # 1 hour

async def get_certificate_cached(certificate_id: str) -> dict:
    """Get certificate with caching"""
    cache_key = f"certificate:{certificate_id}"
    
    # Try cache first
    client = redis.Redis(host='localhost', port=6379, db=0)
    cached = client.get(cache_key)
    
    if cached:
        return json.loads(cached)
    
    # Fetch from API
    cert = await client.get(f"/v1/certificates/{certificate_id}")
    
    # Store in cache
    client.setex(cache_key, CACHE_TTL, json.dumps(cert))
    
    return cert
```

### 5. Monitoring API Usage

```python
import time

class TruthLayerMonitor:
    """Monitor API usage and performance"""
    
    def __init__(self):
        self.request_count = 0
        self.success_count = 0
        self.error_count = 0
        self.latencies = []
    
    async def tracked_certify(self, client, claim: str) -> dict:
        """Track certification with metrics"""
        start = time.time()
        
        try:
            result = await client.certify(claim)
            latency = (time.time() - start) * 1000  # ms
            
            self.request_count += 1
            self.success_count += 1
            self.latencies.append(latency)
            
            # Alert on slow response
            if latency > 500:
                print(f"⚠️ Slow response: {latency:.0f}ms")
            
            return result
        
        except Exception as e:
            self.request_count += 1
            self.error_count += 1
            raise
    
    def get_stats(self) -> dict:
        """Get performance statistics"""
        if not self.latencies:
            return {}
        
        avg_latency = sum(self.latencies) / len(self.latencies)
        p95_latency = sorted(self.latencies)[int(len(self.latencies) * 0.95)]
        success_rate = (self.success_count / self.request_count) * 100
        
        return {
            "total_requests": self.request_count,
            "success_rate": f"{success_rate:.1f}%",
            "avg_latency_ms": f"{avg_latency:.1f}",
            "p95_latency_ms": f"{p95_latency:.1f}",
            "error_count": self.error_count
        }
```

### 6. Legal Compliance

```python
def store_for_auditable_purpose(result: dict):
    """Store certificate for legal/audit purposes"""
    import hashlib
    
    audit_record = {
        # Claim details
        "original_claim": result.get("claim"),
        
        # Verification results
        "verdict": result["verdict"],
        "confidence": result["confidence"],
        "entity_grounding": result["entity_grounding"],
        "relation_preservation": result["relation_preservation"],
        
        # Cryptographic proof
        "certificate_id": result["certificate_id"],
        "proof_hash": result["proof_hash"],
        "verification_timestamp": result["issued_at"],
        "evidence_sources": [e["source"] for e in result["evidence"]],
        
        # Regulatory compliance
        "verified_by": "TruthLayer AI Verification Platform",
        "verification_method": "HalluGraph + FDA Data Alignment",
        "data_sources": ["openFDA/drug/label"],
        "compliance_notes": "Per 21 CFR Part 11 - Electronic Records",
    }
    
    # Store in immutable storage
    with open(f"audit_{result['certificate_id']}.json", "w") as f:
        json.dump(audit_record, f, indent=2)
    
    return audit_record
```

---

## SDKs & Libraries

### Official SDKs (Coming Soon)

We're planning to release official SDKs in these languages:
- Python SDK (`pip install truthlayer`)
- JavaScript/TypeScript SDK (`npm install @truthlayer/sdk`)
- Go SDK (`go get github.com/truthlayer/go-sdk`)
- Java SDK (`mvn install io.truthlayer:truthlayer-sdk`)

### Community Libraries

Check our GitHub for community-maintained SDKs:
- https://github.com/truthlayer/python-sdk (unofficial)
- https://github.com/truthlayer/node-sdk (unofficial)

---

## Support

### Documentation
- API Reference: https://docs.truthlayer.io
- Getting Started: https://docs.truthlayer.io/quickstart
- Examples: https://github.com/truthlayer/examples

### Contact
- Email: support@truthlayer.io
- Slack: https://truthlayer.slack.com
- Status Page: https://status.truthlayer.io

### Rate Limit Support
Need higher rate limits? Contact us about:
- Growth tier upgrades
- Enterprise solutions
- Custom SLAs

### Issues & Bugs
- Report bugs: https://github.com/truthlayer/api/issues
- Feature requests: https://github.com/truthlayer/api/discussions

---

## Glossary

| Term | Definition |
|-------|------------|
| **Verdict** | Certification result: "certified", "rejected", "pending_review" |
| **Confidence** | System confidence (0.0-1.0). Higher = more confident |
| **Entity Grounding (EG)** | HalluGraph metric: proportion of claim entities in source documents |
| **Relation Preservation (RP)** | HalluGraph metric: proportion of relations supported by evidence |
| **Risk Level** | Assessment: "low", "medium", "high" |
| **Proof Hash** | SHA-256 hash of certificate data for tamper-evidence |
| **Certificate ID** | Unique identifier: `TL-{DOMAIN}-{DATE}-{RANDOM}` |
| **Expert Review** | Human-in-the-loop review via PharmDs in Argilla |

---

## Version History

| Version | Date | Changes |
|---------|--------|---------|
| 1.0.0 | 2024-01-20 | Initial API release with Pharma certification |

---

*Last Updated: January 20, 2024*
