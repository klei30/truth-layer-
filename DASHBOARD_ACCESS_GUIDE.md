# TruthLayer Dashboard & Testing Summary

## Test Results - All Tests Passed! ✅

```
TOTAL: 27 passed, 0 failed

Results by Category:
✅ Health:           2 passed
✅ Certify:          3 passed
✅ Temporal:         3 passed
✅ Async:            3 passed
✅ Audit:            6 passed
✅ API Key:          4 passed
✅ Reviews:          3 passed
✅ Services:         3 passed
```

---

## 🎯 Quick Access to All Dashboards

| Dashboard | URL | Purpose |
|-----------|-----|---------|
| **FastAPI Docs** | http://localhost:8000/docs | Interactive API testing |
| **Demo UI** | http://localhost:8000/demo | User-friendly testing interface |
| **Admin Dashboard** | http://localhost:8000/admin | View certificates & audit logs |
| **Database (Adminer)** | http://localhost:8080 | Query raw database data |
| **Temporal UI** | http://localhost:8088 | Monitor async workflows |
| **Argilla Expert Review** | http://localhost:6900 | Review pending expert tasks |
| **Prometheus Metrics** | http://localhost:8000/metrics | System performance metrics |

---

## 📊 Database Access

### Login Credentials
```
URL: http://localhost:8080
System: PostgreSQL
Server: postgres
Username: truthlayer
Password: truthlayer_dev_2024
Database: truthlayer
```

### Key Queries

#### View All Certificates
```sql
SELECT 
    id,
    claim_text,
    verdict,
    confidence_score,
    entity_grounding,
    relation_preservation,
    risk_level,
    issued_at
FROM certificates
ORDER BY issued_at DESC
LIMIT 20;
```

#### View Pending Expert Review Tasks
```sql
SELECT 
    id,
    claim_text,
    status,
    priority,
    confidence,
    entity_grounding,
    relation_preservation,
    created_at
FROM expert_tasks
WHERE status = 'pending'
ORDER BY 
    priority DESC,
    created_at ASC;
```

#### Count All Facts (Database Size)
```sql
SELECT COUNT(*) FROM facts;
```

#### View Certificates by Verdict
```sql
SELECT 
    verdict,
    COUNT(*) as count,
    AVG(confidence_score) as avg_confidence,
    AVG(entity_grounding) as avg_eg,
    AVG(relation_preservation) as avg_rp
FROM certificates
GROUP BY verdict;
```

#### View Recent Audit Logs
```sql
SELECT 
    certificate_id,
    action,
    actor,
    timestamp,
    details
FROM audit_logs
ORDER BY timestamp DESC
LIMIT 20;
```

---

## 🏥 Argilla Expert Review Interface

### Access
```
URL: http://localhost:6900
Username: owner
Password: 12345678
```

### What You'll See
1. **Pending Review Tasks** - Claims that need human verification
2. **Task Details**:
   - Claim text
   - Evidence from FDA
   - Entity Grounding score
   - Relation Preservation score
   - Confidence score
   - Risk level

### How to Review
1. Login to Argilla
2. Navigate to the "truthlayer" workspace (or default workspace)
3. Click on pending tasks
4. Review each claim and evidence
5. Provide verdict: `approved`, `rejected`, or `needs_info`
6. Add expert notes for documentation

### Current Status
Based on test results:
- **Total Certificates Issued**: 21
- **Pending Expert Reviews**: 13
- **Total Audit Logs**: 54

---

## ⏱️ Temporal Workflow Dashboard

### Access
```
URL: http://localhost:8088
```

### What You Can Monitor
1. **Workflows** - All async verification workflows
2. **Workflow Executions** - History of all runs
3. **Task Queues** - Pending tasks for workers
4. **Worker Status** - Active workers

### Workflow Details
- **Task Queue**: `truthlayer-verification`
- **Status**: Connected
- **Workflow ID Pattern**: `verify-{random_id}`

---

## 📈 Key System Metrics

### Performance
- **Average Response Time**: <1s per certification
- **Confidence Threshold**: 0.70 (70%)
- **Entity Grounding Threshold**: 0.70
- **Relation Preservation Threshold**: 0.60

### Data Volume
- **FDA Facts**: 321 with vector embeddings
- **Certificates Issued**: 21
- **Expert Tasks**: 13 pending
- **Audit Logs**: 54

### Quality Metrics (From Tests)
- **Entity Grounding (EG)**: 1.0 (perfect for test claim)
- **Relation Preservation (RP)**: 1.0 (perfect for test claim)
- **Average Confidence**: 0.78 (78%)

---

## 🧪 Test Scenarios Executed

### High Confidence (Auto-Certified) ✅
1. "Acetaminophen can temporarily relieve minor aches and pains"
   - Verdict: certified
   - Confidence: 0.78
   - EG: 1.0
   - RP: 1.0

### Medium Confidence (Pending Review) ⏳
Claims with:
- Risk terms (e.g., "severe", "fatal", "contraindication")
- Complex dosing scenarios
- Special populations (elderly, pregnant)

### Low Confidence (Rejected) ❌
Claims with:
- No evidence in database
- False information
- Impossible claims

---

## 🚀 Quick Testing Commands

### Test Health Check
```bash
curl http://localhost:8000/v1/health
```

### Certify a Claim (with API key)
```bash
curl -X POST http://localhost:8000/v1/certify \
  -H "Content-Type: application/json" \
  -H "X-API-Key: truthlayer_dev_key_2024" \
  -d '{
    "claim": "Ibuprofen maximum daily dose is 3200mg for adults",
    "domain": "pharma"
  }'
```

### View Certificates
```bash
curl -H "X-API-Key: truthlayer_dev_key_2024" \
  http://localhost:8000/v1/certificates
```

### Get Audit Stats
```bash
curl -H "X-API-Key: truthlayer_dev_key_2024" \
  http://localhost:8000/v1/audit/stats
```

---

## 📋 API Endpoints Available

### Public (No API Key Required)
- `GET /` - API info
- `GET /docs` - Interactive documentation
- `GET /redoc` - Alternative documentation
- `GET /demo` - Demo UI
- `GET /admin` - Admin dashboard
- `GET /v1/health` - Health check
- `GET /metrics` - Prometheus metrics

### Protected (API Key Required)
- `POST /v1/certify` - Main certification endpoint
- `GET /v1/certificates` - List all certificates
- `GET /v1/certificates/{id}` - Get specific certificate
- `POST /v1/verify/async` - Async verification (Temporal)
- `GET /v1/proofs/{id}` - Verify proof hash
- `GET /v1/audit/logs` - Query audit logs
- `GET /v1/audit/stats` - Get audit statistics
- `GET /v1/expert/reviews/pending` - List pending expert reviews
- `POST /v1/expert/reviews/{id}/verdict` - Submit expert verdict

---

## 🎯 Certification Workflow

```
1. SUBMIT CLAIM
   POST /v1/certify
   ↓
2. RETRIEVE EVIDENCE
   Semantic search over 321 FDA facts
   ↓
3. HALLUGRAPH ANALYSIS
   Entity Grounding (EG): Do entities exist in evidence?
   Relation Preservation (RP): Do relations match evidence?
   ↓
4. VALIDATION
   Rule-based checks (Great Expectations)
   ↓
5. CONFIDENCE SCORING
   Cleanlab-inspired uncertainty quantification
   ↓
6. RISK ASSESSMENT
   Low/Medium/High classification
   ↓
7a. AUTO-CERTIFY (if confident enough)
   Issue certificate with SHA-256 proof hash
   ↓
7b. ROUTE TO EXPERT (if uncertain)
   Submit to Argilla for human review
   ↓
8. RETURN RESULT
   - Verdict: certified/rejected/pending_review
   - Confidence score
   - Evidence
   - Risk level
   - Proof hash (if certified)
```

---

## 📝 Next Steps for Testing

### 1. Test More Claims
Use the demo UI at http://localhost:8000/demo to test:
- Different drug claims
- Dosage information
- Indications and contraindications
- Warnings and side effects

### 2. Review Expert Tasks
1. Login to Argilla at http://localhost:6900 (owner/12345678)
2. Review pending tasks
3. Provide verdicts
4. See how expert decisions update certificates

### 3. Monitor Workflows
1. Visit Temporal UI at http://localhost:8088
2. Submit an async verification request
3. Watch the workflow execution in real-time

### 4. Explore the Database
1. Connect to Adminer at http://localhost:8080
2. Run the queries above
3. Explore certificates, expert_tasks, and audit_logs tables

### 5. Test Proof Verification
1. Get a certificate ID from the database
2. Call `/v1/proofs/{id}` to verify
3. Check that proof hash matches (tamper-evident)

---

## 🔍 Debugging Tips

### If Certification Always Rejects
- Check threshold settings in `config/settings.py`
- Verify facts are loaded in database
- Check HalluGraph detection logs

### If No Evidence Found
- Verify FDA data ingestion completed
- Check fact embeddings were generated
- Test semantic search directly

### If Expert Review Not Working
- Verify Argilla is running at http://localhost:6900
- Check Temporal connection at http://localhost:8088
- Review logs in `main.py` console

### If API Key Required
- Add header: `X-API-Key: truthlayer_dev_key_2024`
- Or set `require_api_key=False` in settings for testing

---

## 📊 Current System Health

### Services Running
- ✅ PostgreSQL + pgvector (Port 5432)
- ✅ Redis (Port 6379)
- ✅ Adminer (Port 8080)
- ✅ Elasticsearch (Port 9200)
- ✅ Temporal Server (Port 7233)
- ✅ Temporal UI (Port 8088)
- ✅ Argilla (Port 6900)
- ✅ FastAPI (Port 8000)

### Test Results Summary
- **All Tests Passed**: 27/27 ✅
- **API Health**: OK
- **Database**: Connected
- **Temporal**: Connected
- **Argilla**: Reachable
- **Elasticsearch**: Reachable

---

## 🎉 Conclusion

Your TruthLayer platform is **fully operational** with:
- ✅ 321 FDA facts loaded with vector embeddings
- ✅ Semantic search working
- ✅ HalluGraph detection active (EG + RP)
- ✅ Confidence scoring functional
- ✅ Expert review integration working
- ✅ Cryptographic proof generation
- ✅ Complete audit trail
- ✅ Async workflows via Temporal
- ✅ All 27 tests passing

**Ready for beta customers!** 🚀
