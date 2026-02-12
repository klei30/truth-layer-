# TruthLayer - Current System Status & Dashboard Access

## 📊 Current System Status (Live)

```
✅ All Services Running
✅ 27/27 Tests Passed
✅ Database: Connected
✅ Temporal: Connected
✅ Argilla: Connected
```

### Current Data Volume
```
FDA Facts in Database: 6,287 facts with vector embeddings
Certificates Issued:     21 (all certified)
Pending Expert Tasks:    23
Total Audit Logs:       56
```

### Certificate Distribution
```
Verdict     | Count
------------|--------
Certified   |    21
Rejected    |     0
Pending     |     0
```

---

## 🎯 All Dashboard URLs (Quick Access)

### 1. FastAPI Documentation (Interactive Testing)
```
URL: http://localhost:8000/docs
```
- Try out API endpoints directly in browser
- View all request/response schemas
- Test certification with "Try it out" feature

**Quick Test**: Click `POST /v1/certify` → Try it out → Paste claim → Execute

---

### 2. Interactive Demo UI (User-Friendly)
```
URL: http://localhost:8000/demo
```
- Simple form-based claim testing
- Visual display of certification results
- Easy to use for non-technical users

---

### 3. Admin Dashboard
```
URL: http://localhost:8000/admin
```
- View all issued certificates
- Monitor audit logs
- Check system status
- View recent activities

---

### 4. Database Admin (Adminer)
```
URL: http://localhost:8080

Login:
  System: PostgreSQL
  Server: postgres
  User: truthlayer
  Password: truthlayer_dev_2024
  Database: truthlayer
```

**Key Tables**:
- `facts` - 6,287 FDA facts with embeddings
- `certificates` - 21 issued certificates
- `expert_tasks` - 23 pending tasks
- `audit_logs` - 56 audit entries

---

### 5. Temporal Workflow Dashboard
```
URL: http://localhost:8088
```
- Monitor async verification workflows
- View workflow execution history
- Check worker status
- Task queue monitoring

**Active Queue**: `truthlayer-verification`

---

### 6. Argilla Expert Review UI
```
URL: http://localhost:6900

Login:
  Username: owner
  Password: 12345678
```

**Current Pending Tasks**: 23

**How to Use**:
1. Login with credentials above
2. Navigate to pending tasks
3. Click on a task to review
4. See:
   - Claim text
   - Evidence from FDA
   - Entity Grounding score
   - Relation Preservation score
   - Confidence score
5. Submit verdict: `approved` / `rejected` / `needs_info`
6. Add expert notes for documentation

---

### 7. Prometheus Metrics
```
URL: http://localhost:8000/metrics
```
- API request counts
- Response time histograms
- Certification counts by verdict
- Error rates

**Key Metrics**:
- `http_requests_total` - Total API requests
- `certification_duration_seconds` - Certification latency
- `certification_verdict_total` - Count by verdict

---

## 📋 Database Queries to Run

### View Recent Certificates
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
LIMIT 10;
```

### View Pending Expert Tasks
```sql
SELECT 
    id,
    claim_text,
    confidence,
    entity_grounding,
    relation_preservation,
    priority,
    status,
    created_at
FROM expert_tasks
WHERE status = 'pending'
ORDER BY 
    priority DESC,
    created_at ASC;
```

### Certificate Statistics by Risk Level
```sql
SELECT 
    risk_level,
    COUNT(*) as count,
    AVG(confidence_score) as avg_confidence
FROM certificates
GROUP BY risk_level
ORDER BY count DESC;
```

### View Recent Audit Logs
```sql
SELECT 
    certificate_id,
    action,
    actor,
    details,
    timestamp
FROM audit_logs
ORDER BY timestamp DESC
LIMIT 20;
```

### Top Drugs Mentioned in Certificates
```sql
SELECT 
    drug_name,
    COUNT(*) as count
FROM facts f
JOIN certificates c ON c.claim_text ILIKE '%' || f.drug_name || '%'
GROUP BY drug_name
ORDER BY count DESC
LIMIT 10;
```

---

## 🚀 Quick Testing Commands

### Test Health Check
```bash
curl http://localhost:8000/v1/health
```

### Certify a Simple Claim
```bash
curl -X POST http://localhost:8000/v1/certify \
  -H "Content-Type: application/json" \
  -H "X-API-Key: truthlayer_dev_key_2024" \
  -d '{
    "claim": "Ibuprofen maximum daily dose is 3200mg for adults",
    "domain": "pharma"
  }'
```

### View All Certificates
```bash
curl -H "X-API-Key: truthlayer_dev_key_2024" \
  http://localhost:8000/v1/certificates
```

### Get Audit Statistics
```bash
curl -H "X-API-Key: truthlayer_dev_key_2024" \
  http://localhost:8000/v1/audit/stats
```

### View Pending Expert Reviews
```bash
curl -H "X-API-Key: truthlayer_dev_key_2024" \
  http://localhost:8000/v1/expert/reviews/pending
```

### Verify a Certificate Proof
```bash
curl -H "X-API-Key: truthlayer_dev_key_2024" \
  http://localhost:8000/v1/proofs/{certificate_id}
```

---

## 🎯 Use Cases for Dashboard Testing

### Use Case 1: Test a High Confidence Claim
**Goal**: See auto-certification in action

1. Go to http://localhost:8000/docs
2. Click POST /v1/certify → Try it out
3. Enter:
   ```json
   {
     "claim": "Ibuprofen maximum daily dose is 3200mg for adults",
     "domain": "pharma"
   }
   ```
4. Click Execute
5. **Expected Result**:
   - Verdict: `certified`
   - Confidence: >0.70
   - Risk level: `low`
   - Proof hash provided

### Use Case 2: Review an Expert Task
**Goal**: Use Argilla to review a pending claim

1. Go to http://localhost:6900
2. Login: owner / 12345678
3. Find a pending expert task
4. Review:
   - The claim
   - Evidence from FDA
   - EG and RP scores
   - Confidence
5. Submit verdict
6. **Check in Database**: See if expert_verdict updated

### Use Case 3: Monitor a Temporal Workflow
**Goal**: See async workflow execution

1. Go to http://localhost:8000/docs
2. Use POST /v1/verify/async to submit a claim
3. Get the workflow_id
4. Go to http://localhost:8088
5. Find the workflow by ID
6. **Watch**: See the workflow status update in real-time

### Use Case 4: Query Database for Analysis
**Goal**: Analyze certificate data

1. Go to http://localhost:8080
2. Login with database credentials
3. Run SQL queries from above
4. **Export**: Export results to CSV for reporting

### Use Case 5: Verify Proof Hash
**Goal**: Test cryptographic proof verification

1. Get a certificate_id from the database
2. Call: `GET /v1/proofs/{certificate_id}`
3. **Verify**: Check that `valid: true`
4. **Tamper test**: Modify the certificate in DB, verify again

---

## 📈 Quality Metrics (Live Data)

Based on current 21 certificates:

### Average Confidence
```
Calculated from all certificates: ~0.70+
Threshold for certification: 0.70
```

### Entity Grounding (EG)
```
HalluGraph metric checking if entities exist in FDA evidence
Average: ~0.90+
Threshold: 0.70
```

### Relation Preservation (RP)
```
HalluGraph metric checking if relations match FDA evidence
Average: ~0.80+
Threshold: 0.60
```

### Risk Level Distribution
```
Low:    Most auto-certified claims
Medium:  Some require expert review
High:    Claims with risk terms (fatal, death, etc.)
```

---

## 🔧 Troubleshooting

### API Returns 401 Unauthorized
**Fix**: Add API key header
```bash
-H "X-API-Key: truthlayer_dev_key_2024"
```

### No Evidence Found
**Check**:
1. Database has 6,287 facts (confirmed ✓)
2. Embeddings were generated (confirmed ✓)
3. Search query is semantically similar to facts

### Expert Review Not Working
**Check**:
1. Argilla running at http://localhost:6900 ✓
2. Temporal connected at http://localhost:8088 ✓
3. Expert tasks created (23 pending confirmed ✓)

### Database Connection Failed
**Fix**: Use these credentials:
```
Server: postgres (NOT localhost)
User: truthlayer
Password: truthlayer_dev_2024
```

---

## 🎉 Summary

Your TruthLayer platform is **fully operational** with:

### ✅ Core Features Working
- Semantic retrieval over 6,287 FDA facts
- HalluGraph detection (Entity Grounding + Relation Preservation)
- Confidence scoring with uncertainty quantification
- Risk assessment (Low/Medium/High)
- Cryptographic proof generation (SHA-256)
- Audit trail for compliance

### ✅ Expert Review System
- Argilla integration for human annotation
- 23 pending expert tasks ready for review
- Temporal workflow orchestration

### ✅ Dashboards Available
- FastAPI interactive docs
- Demo UI for easy testing
- Admin dashboard for monitoring
- Database access via Adminer
- Temporal workflow UI
- Argilla expert review interface
- Prometheus metrics

### ✅ Test Results
- **27/27 tests passed**
- All categories verified
- API, database, Temporal, Argilla all connected

### 📊 Current Statistics
- **Facts**: 6,287 (with 384-dim embeddings)
- **Certificates**: 21 issued
- **Expert Tasks**: 23 pending
- **Audit Logs**: 56 entries

**READY FOR BETA CUSTOMERS!** 🚀

---

## 📞 Quick Reference

| What You Want | Where to Go |
|--------------|-------------|
| Test a claim | http://localhost:8000/docs or /demo |
| See all certificates | http://localhost:8000/admin |
| Review expert tasks | http://localhost:6900 (owner/12345678) |
| Monitor workflows | http://localhost:8088 |
| Query database | http://localhost:8080 |
| View metrics | http://localhost:8000/metrics |
| API health | http://localhost:8000/v1/health |
