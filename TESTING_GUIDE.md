# TruthLayer End-to-End Testing Guide

## Quick Start

### Step 1: Start Services
```bash
# Start Docker services (PostgreSQL, Redis, Elasticsearch, Temporal, Argilla)
docker compose up -d

# Verify services are running
docker compose ps
```

### Step 2: Start API Server
```bash
# Activate virtual environment
.\venv\Scripts\activate

# Start the API
python main.py
```

### Step 3: Verify Health
```bash
curl http://localhost:8000/v1/health
```

---

## All API Endpoints

### Authentication
All protected endpoints require header: `X-API-Key: tl-dev-key-2026`

### Public Endpoints (No Auth Required)
| Method | Endpoint | Description |
|--------|----------|-------------|
| GET | `/` | API info |
| GET | `/docs` | Swagger UI |
| GET | `/redoc` | ReDoc UI |
| GET | `/demo` | Demo UI |
| GET | `/admin` | Admin dashboard |
| GET | `/v1/health` | Health check |
| GET | `/metrics` | Prometheus metrics |

### Protected Endpoints (Require API Key)

#### Certification
| Method | Endpoint | Description |
|--------|----------|-------------|
| POST | `/v1/certify` | Certify a single claim |
| POST | `/v1/certify/batch` | Certify multiple claims |

#### Certificates
| Method | Endpoint | Description |
|--------|----------|-------------|
| GET | `/v1/certificates/{id}` | Get certificate by ID |
| GET | `/v1/certificates` | List certificates |

#### Proofs
| Method | Endpoint | Description |
|--------|----------|-------------|
| GET | `/v1/proofs/{id}` | Verify certificate proof |

#### Async Verification
| Method | Endpoint | Description |
|--------|----------|-------------|
| POST | `/v1/verify/async` | Start async verification |
| GET | `/v1/verify/pending` | List pending reviews |
| POST | `/v1/verify/process-reviews` | Process expert reviews |
| GET | `/v1/system/temporal-status` | Temporal connection status |

#### Audit Logs
| Method | Endpoint | Description |
|--------|----------|-------------|
| GET | `/v1/audit/logs` | Get audit logs |
| GET | `/v1/audit/stats` | Get audit statistics |

#### Webhooks
| Method | Endpoint | Description |
|--------|----------|-------------|
| POST | `/v1/webhooks/register` | Register webhook |
| GET | `/v1/webhooks/` | List webhooks |
| GET | `/v1/webhooks/events` | List available events |
| POST | `/v1/webhooks/test` | Test webhook delivery |
| DELETE | `/v1/webhooks/{id}` | Delete webhook |

#### API Keys
| Method | Endpoint | Description |
|--------|----------|-------------|
| POST | `/v1/api-keys` | Generate new API key |
| GET | `/v1/api-keys` | List API keys |
| DELETE | `/v1/api-keys/{id}` | Revoke API key |

#### Ingestion
| Method | Endpoint | Description |
|--------|----------|-------------|
| GET | `/v1/ingest/stats` | Ingestion statistics |
| POST | `/v1/ingest/trigger` | Trigger manual ingestion |
| GET | `/v1/ingest/sources` | List data sources |
| POST | `/v1/ingest/airbyte/webhook` | Airbyte sync webhook |

---

## Web UIs

| Service | URL | Credentials |
|---------|-----|-------------|
| **API Docs** | http://localhost:8000/docs | - |
| **Demo UI** | http://localhost:8000/demo | - |
| **Admin Panel** | http://localhost:8000/admin | - |
| **Argilla (Expert Review)** | http://localhost:6900 | owner / 12345678 |
| **Temporal UI** | http://localhost:8088 | - |
| **Adminer (Database)** | http://localhost:8080 | truthlayer / truthlayer_dev_2024 |
| **Prometheus Metrics** | http://localhost:8000/metrics | - |

---

## Test Commands (curl)

### 1. Health Check
```bash
curl http://localhost:8000/v1/health
```

### 2. Certify a Claim
```bash
curl -X POST http://localhost:8000/v1/certify \
  -H "Content-Type: application/json" \
  -H "X-API-Key: tl-dev-key-2026" \
  -d '{
    "claim": "Ibuprofen is used to treat mild to moderate pain and reduce fever.",
    "domain": "pharma"
  }'
```

### 3. Batch Certification
```bash
curl -X POST http://localhost:8000/v1/certify/batch \
  -H "Content-Type: application/json" \
  -H "X-API-Key: tl-dev-key-2026" \
  -d '{
    "claims": [
      {"claim": "Aspirin can reduce fever.", "claim_id": "test-1"},
      {"claim": "Acetaminophen treats minor pain.", "claim_id": "test-2"}
    ],
    "domain": "pharma"
  }'
```

### 4. Get Certificate
```bash
curl http://localhost:8000/v1/certificates/TL-PHARMA-20260121-XXXXXXXX \
  -H "X-API-Key: tl-dev-key-2026"
```

### 5. Verify Proof
```bash
curl http://localhost:8000/v1/proofs/TL-PHARMA-20260121-XXXXXXXX \
  -H "X-API-Key: tl-dev-key-2026"
```

### 6. Audit Stats
```bash
curl http://localhost:8000/v1/audit/stats \
  -H "X-API-Key: tl-dev-key-2026"
```

### 7. Register Webhook
```bash
curl -X POST http://localhost:8000/v1/webhooks/register \
  -H "Content-Type: application/json" \
  -H "X-API-Key: tl-dev-key-2026" \
  -d '{
    "url": "https://webhook.site/your-uuid",
    "events": ["certification.completed"],
    "secret": "my-webhook-secret"
  }'
```

### 8. Trigger Ingestion (Dry Run)
```bash
curl -X POST http://localhost:8000/v1/ingest/trigger \
  -H "Content-Type: application/json" \
  -H "X-API-Key: tl-dev-key-2026" \
  -d '{"mode": "daily", "limit": 50, "dry_run": true}'
```

### 9. Get Metrics
```bash
curl http://localhost:8000/metrics
```

### 10. Async Verification
```bash
curl -X POST http://localhost:8000/v1/verify/async \
  -H "Content-Type: application/json" \
  -H "X-API-Key: tl-dev-key-2026" \
  -d '{
    "claim": "Metformin is used to treat type 2 diabetes.",
    "domain": "pharma",
    "priority": "normal"
  }'
```

---

## Run Automated Tests

### Option 1: Full System Test
```bash
python scripts/test_full_system.py
```

### Option 2: All Endpoints Test
```bash
python scripts/test_all_endpoints.py
```

### Option 3: Pytest Suite
```bash
python -m pytest tests/test_api.py -v
```

### Option 4: Individual Test Scripts
```bash
python scripts/test_batch_certification.py
python scripts/test_webhooks.py
python scripts/test_metrics.py
```

---

## Database Queries (via Adminer or psql)

### Check Facts Count
```sql
SELECT COUNT(*) FROM facts;
```

### Check Certificates
```sql
SELECT id, verdict, confidence, issued_at FROM certificates ORDER BY issued_at DESC LIMIT 10;
```

### Check Pending Expert Tasks
```sql
SELECT id, status, priority, created_at FROM expert_tasks WHERE status = 'pending';
```

### Check Audit Logs
```sql
SELECT action, actor, timestamp FROM audit_logs ORDER BY timestamp DESC LIMIT 20;
```

### Check Ingestion Stats
```sql
SELECT ingestion_source, COUNT(*) as count FROM facts GROUP BY ingestion_source;
```

---

## Expected Test Results

### Health Check Response
```json
{
  "status": "healthy",
  "version": "1.0.0",
  "database": "connected",
  "timestamp": "2026-01-21T..."
}
```

### Certification Response
```json
{
  "verdict": "certified|rejected|pending_review",
  "confidence": 0.85,
  "entity_grounding": 0.9,
  "relation_preservation": 0.8,
  "evidence": [...],
  "certificate_id": "TL-PHARMA-20260121-ABC123",
  "proof_hash": "sha256...",
  "risk_level": "low|medium|high"
}
```

### Audit Stats Response
```json
{
  "total_logs": 59,
  "total_certificates": 22,
  "pending_reviews": 23
}
```

---

## Troubleshooting

### API Returns 401 Unauthorized
- Add header: `X-API-Key: tl-dev-key-2026`

### API Returns 500 Internal Server Error
- Check if PostgreSQL is running: `docker compose ps`
- Check logs: `docker compose logs postgres`

### Database Connection Failed
- Verify PostgreSQL: `docker exec truthlayer_postgres psql -U truthlayer -c "SELECT 1;"`

### Temporal Not Connected
- Start Temporal: `docker compose up -d temporal temporal-ui`

### No Facts in Database
- Run ingestion: `python scripts/scheduler.py --mode daily --limit 100`

---

## Success Checklist

- [ ] Health endpoint returns "healthy"
- [ ] Database shows "connected"
- [ ] Can certify a claim (get verdict)
- [ ] Can retrieve certificate by ID
- [ ] Can verify proof hash
- [ ] Audit logs are being recorded
- [ ] Metrics endpoint returns Prometheus data
- [ ] Webhooks can be registered
- [ ] Batch certification works
- [ ] Demo UI loads at /demo
- [ ] Argilla UI accessible at :6900

---

**API Key for Testing:** `tl-dev-key-2026`

**Base URL:** `http://localhost:8000`
