# TruthLayer Pre-Development Plan
**Before Starting API Management UI Development**

Date: 2026-01-22
Current Status: Core verification working, data gaps identified

---

## Executive Summary

✅ **What's Working:**
- Core HalluGraph detection (EG/RP) working correctly
- Fake claim detection fixed (11% confidence, correctly rejected)
- Real claim verification working (Metformin: 91% confidence, certified)
- API infrastructure solid (FastAPI + PostgreSQL + pgvector)
- 6,287 facts from 158 drugs ingested
- Ingestion automation ready (scheduler + Airbyte infrastructure)

❌ **Critical Gaps:**
- **Missing maximum dosage data** (e.g., ibuprofen 3200mg not in DB)
- **Data coverage incomplete** (only 158 drugs, need 500+ common drugs)
- **Airbyte not deployed** (infrastructure ready but not running)
- **No data quality monitoring**
- **No automated data refresh**

---

## Current Database Status

```
Total Facts: 6,287
Unique Drugs: 158
Categories:
  - Dosage: 1,941 facts
  - Indications: 1,142 facts
  - Warnings: 1,372 facts
  - Contraindications: 957 facts
  - Overdosage: 875 facts

Sample Coverage: Acetaminophen, Albuterol, Alprazolam, Amlodipine, etc.
```

### Critical Missing Data Example:
- **Query**: "Maximum daily dose of ibuprofen is 3200mg for adults"
- **Current Result**: 50% entity grounding, 40% confidence, requires review
- **Root Cause**: Database has ibuprofen dosing instructions but NOT maximum daily limits
- **Expected Result**: Should be 90%+ confidence, certified

---

## Phase 1: Data Completeness (MUST DO FIRST)
**Timeline: 1-2 days**

### 1.1 Expand Drug Coverage
**Current**: 158 drugs
**Target**: 500+ most prescribed drugs

**Actions:**
```bash
# Run comprehensive ingestion for top 500 drugs
cd C:\Users\kleya\Desktop\truthlayer
python scripts/ingest_targeted_drugs.py --top-500

# Monitor progress
curl http://localhost:8001/v1/ingest/stats
```

**Priority Drugs** (based on US prescriptions):
- Pain: ibuprofen, acetaminophen, naproxen, tramadol
- Antibiotics: amoxicillin, azithromycin, doxycycline
- Heart: lisinopril, amlodipine, metoprolol, atorvastatin
- Diabetes: metformin, glipizide, insulin (all types)
- Mental health: sertraline, escitalopram, bupropion
- Thyroid: levothyroxine
- Asthma: albuterol, fluticasone

### 1.2 Add Maximum Dosage Data
**Problem**: Current ingestion extracts "dosage and administration" section but misses maximum limits

**Solution**: Enhance extraction to capture:
- "Maximum daily dose"
- "Do not exceed"
- "Maximum recommended dose"
- "Total daily dosage should not exceed"

**File to modify**: `scripts/ingest_targeted_drugs.py`

Add pattern matching for maximum dose sections.

### 1.3 Add Drug Interaction Data
**Source**: OpenFDA drug/event.json API
**Value**: Warns about dangerous drug combinations

---

## Phase 2: Automated Data Pipeline (RECOMMENDED)
**Timeline: 1 day**

### 2.1 Deploy Airbyte (Optional but Recommended)

**Why**: Currently using scheduler scripts. Airbyte provides:
- Web UI for managing data sources
- Built-in scheduling and monitoring
- Easy to add new sources (PubMed, DrugBank, etc.)
- Automated data quality checks

**Deploy:**
```bash
# Start Airbyte
cd C:\Users\kleya\Desktop\truthlayer
docker-compose up -d airbyte

# Access UI
http://localhost:8000

# Configure connection using existing configs:
# - airbyte/config/source_openfda.json
# - airbyte/config/destination_postgres.json
# - airbyte/config/connection_fda_postgres.json
```

**Alternative**: Keep using scheduler (faster for MVP)
```bash
# Set up cron job for daily updates
crontab -e
0 2 * * * cd /path/to/truthlayer && python scripts/scheduler.py --mode full
```

### 2.2 Set Up Data Quality Monitoring

**File**: `scripts/monitor_data_quality.py` (CREATE THIS)

```python
# Monitor:
# - Facts ingested per day
# - Drug coverage gaps
# - Stale data (> 90 days old)
# - Duplicate detection
# - Embedding quality checks
```

**Alert when:**
- No new facts in 7 days
- Coverage drops below threshold
- Ingestion errors exceed 5%

---

## Phase 3: Fix Known Issues
**Timeline: 2-3 hours**

### 3.1 Remove Debug Logging
**Files to clean:**
- `core/hallugraph/detector.py` - Remove `logger.warning` for CALCULATE_ALIGNMENT
- Keep INFO level for production

### 3.2 Optimize Entity Normalization
**Issue**: "3200mg" vs "3200 mg" (space sensitivity)

**Fix in**: `core/hallugraph/entity_extractor.py`

Add normalization for:
```python
def normalize_dosage(self, text: str) -> str:
    """Normalize dosage strings: 3200mg -> 3200mg, 3200 mg -> 3200mg"""
    return re.sub(r'(\d+)\s*(mg|g|ml)', r'\1\2', text.lower())
```

### 3.3 Enhance Relation Extraction for Dosage Limits
**File**: `core/hallugraph/relation_analyzer.py`

Add patterns:
```python
DOSAGE_LIMIT_PATTERNS = [
    r'maximum (?:daily )?dose (?:is |of )?(\d+\s*mg)',
    r'do not exceed (\d+\s*mg)',
    r'should not exceed (\d+\s*mg)',
    r'total (?:daily )?dosage.*?(\d+\s*mg)',
]
```

---

## Phase 4: Production Readiness Checklist
**Timeline: 1 day**

### 4.1 API Performance
- [x] CORS configured
- [x] API key authentication working
- [x] Rate limiting enabled
- [ ] **TODO**: Add response caching (Redis TTL: 1 hour for certifications)
- [ ] **TODO**: Add request timeout handling (30s max)
- [ ] **TODO**: Add bulk certification endpoint optimization

### 4.2 Database Optimization
- [x] Vector indexes created (pgvector)
- [x] Indexes on drug_name, category
- [ ] **TODO**: Add composite index on (drug_name, category)
- [ ] **TODO**: Vacuum analyze after large ingestion
- [ ] **TODO**: Set up connection pooling (current: AsyncSessionLocal)

### 4.3 Monitoring & Observability
- [x] Prometheus metrics configured
- [x] Audit logs enabled
- [ ] **TODO**: Set up Grafana dashboards
- [ ] **TODO**: Add alerting (PagerDuty/Slack)
- [ ] **TODO**: Add uptime monitoring (UptimeRobot/Pingdom)

### 4.4 Testing
- [ ] **TODO**: Create test suite for:
  - HalluGraph detection edge cases
  - Data ingestion validation
  - API endpoint integration tests
  - Load testing (100 concurrent requests)

### 4.5 Documentation
- [x] API documentation (FastAPI /docs)
- [ ] **TODO**: Data schema documentation
- [ ] **TODO**: Ingestion pipeline documentation
- [ ] **TODO**: Deployment guide
- [ ] **TODO**: Troubleshooting runbook

---

## Phase 5: Data Validation Before UI Launch
**Timeline: 1 day**

### 5.1 Run Comprehensive Tests

**Test Suite** (CREATE: `scripts/validate_production_readiness.py`):

```python
async def validate_readiness():
    tests = []

    # Test 1: Top 50 drug claims
    for drug in TOP_50_DRUGS:
        claim = f"{drug} is used to treat [condition]"
        result = await certify(claim)
        tests.append({
            'drug': drug,
            'has_evidence': result['confidence'] > 0.5,
            'confidence': result['confidence']
        })

    # Test 2: Maximum dosage claims
    dosage_tests = [
        "The maximum daily dose of ibuprofen is 3200mg",
        "Acetaminophen maximum is 4000mg per day",
        "Aspirin can be taken up to 4g daily",
    ]

    # Test 3: Fake claims detection
    fake_tests = [
        "Magical cure for all diseases",
        "Drug X cures cancer instantly",
        "Take 50000mg of aspirin daily",
    ]

    # Generate report
    print(f"Coverage: {sum(t['has_evidence'] for t in tests)}/{len(tests)}")
    print(f"Avg Confidence: {mean(t['confidence'] for t in tests):.2f}")
```

### 5.2 Success Criteria

**Before UI launch, ensure:**
- [ ] ≥90% of top 100 drugs have evidence
- [ ] ≥95% of true claims get confidence >70%
- [ ] ≥95% of fake claims get confidence <30%
- [ ] API response time <2s for 95th percentile
- [ ] Zero critical bugs in issue tracker
- [ ] Data freshness <7 days old

---

## Phase 6: API Management UI Requirements
**What the UI needs from the backend**

### 6.1 Required API Endpoints (VERIFY EXIST)

**User Management:**
- [ ] POST `/v1/users/register`
- [ ] POST `/v1/users/login`
- [ ] GET `/v1/users/profile`
- [ ] PUT `/v1/users/profile`

**API Key Management:**
- [x] POST `/v1/api-keys/generate` (EXISTS)
- [x] GET `/v1/api-keys/list` (EXISTS)
- [x] DELETE `/v1/api-keys/{id}` (EXISTS)
- [ ] **TODO**: GET `/v1/api-keys/{id}/usage` (usage stats)
- [ ] **TODO**: PUT `/v1/api-keys/{id}/rate-limit` (adjust limits)

**Analytics Dashboard:**
- [ ] **TODO**: GET `/v1/analytics/usage` (requests per day/week/month)
- [ ] **TODO**: GET `/v1/analytics/certifications` (certified vs rejected)
- [ ] **TODO**: GET `/v1/analytics/top-drugs` (most queried drugs)
- [ ] **TODO**: GET `/v1/analytics/confidence-distribution`
- [x] GET `/v1/audit/stats` (EXISTS - basic stats)

**Billing (if needed):**
- [ ] **TODO**: GET `/v1/billing/usage` (API calls, cost)
- [ ] **TODO**: GET `/v1/billing/invoices`
- [ ] **TODO**: POST `/v1/billing/upgrade-plan`

**Admin:**
- [x] GET `/v1/ingest/stats` (EXISTS)
- [x] POST `/v1/ingest/trigger` (EXISTS)
- [ ] **TODO**: GET `/v1/admin/users` (user management)
- [ ] **TODO**: PUT `/v1/admin/users/{id}/quota`

### 6.2 UI Features Roadmap

**Dashboard (Priority 1):**
- API key management (create, revoke, rotate)
- Usage metrics (requests, latency, success rate)
- Recent certifications (timeline view)
- Quick test interface

**Analytics (Priority 2):**
- Request volume over time
- Confidence score distribution
- Top verified drugs
- Error rate tracking

**Settings (Priority 3):**
- Profile management
- Notification preferences
- Webhook configuration
- Team member management

---

## Recommended Implementation Order

### Week 1: Data Foundation
1. **Day 1-2**: Run comprehensive drug ingestion (500+ drugs)
2. **Day 3**: Fix dosage normalization and maximum dose extraction
3. **Day 4**: Run validation tests, fix gaps
4. **Day 5**: Data quality monitoring setup

### Week 2: Production Readiness
1. **Day 1**: Performance optimization (caching, indexing)
2. **Day 2**: Missing API endpoints (analytics, usage stats)
3. **Day 3**: Testing suite (unit + integration)
4. **Day 4**: Documentation + deployment guide
5. **Day 5**: Final validation, go/no-go decision

### Week 3: UI Development
1. **Day 1-2**: Dashboard layout + API key management
2. **Day 3-4**: Analytics views + charts
3. **Day 5**: Settings + admin panel

---

## Critical Blockers to Resolve NOW

### 🚨 Blocker 1: Incomplete Dosage Data
**Impact**: True claims like "ibuprofen 3200mg max" get rejected
**Fix**: Run enhanced ingestion script
**Timeline**: 4 hours

### 🚨 Blocker 2: Missing Analytics Endpoints
**Impact**: Can't build meaningful dashboard
**Fix**: Create `/v1/analytics/*` endpoints
**Timeline**: 1 day

### 🚨 Blocker 3: No User Management
**Impact**: Can't have multi-user UI
**Fix**: Add user auth + JWT tokens
**Timeline**: 2 days (or use Auth0/Clerk for faster MVP)

---

## Quick Wins (Do These First)

1. **Run full drug ingestion** (2 hours)
   ```bash
   python scripts/scheduler.py --mode full
   ```

2. **Fix dosage normalization** (1 hour)
   - Edit `entity_extractor.py`
   - Add space-insensitive matching

3. **Test top 50 drugs** (1 hour)
   - Create validation script
   - Identify gaps

4. **Create analytics endpoints** (4 hours)
   - Basic usage stats
   - Confidence distribution
   - Top drugs

---

## Summary: Ready to Start UI?

**Current Answer: NOT YET**

**Must Complete First:**
1. ✅ Core verification working (DONE)
2. ❌ Data coverage >90% for top 100 drugs (CURRENT: ~30%)
3. ❌ Analytics API endpoints (CURRENT: 0%)
4. ❌ User management system (CURRENT: only API keys)

**Recommended Path:**
- **Option A (Fast MVP)**: Fix data gaps (1-2 days), skip user auth (use single admin), start UI
- **Option B (Production Ready)**: Complete all phases (2-3 weeks), then launch

**My Recommendation: Option A**
- Get data to 90% coverage
- Build basic dashboard with existing API key system
- Add user auth in v2 after validating UI usefulness

---

## Next Commands to Run

```bash
# 1. Check current API server
curl http://localhost:8001/v1/health

# 2. Check ingestion stats
curl -H "X-API-Key: tl-dev-key-2026" http://localhost:8001/v1/ingest/stats

# 3. Run comprehensive ingestion (will take 1-2 hours)
cd C:\Users\kleya\Desktop\truthlayer
python scripts/scheduler.py --mode full --limit 5000

# 4. Monitor progress (run in separate terminal)
watch -n 30 'curl -s -H "X-API-Key: tl-dev-key-2026" http://localhost:8001/v1/ingest/stats'

# 5. After ingestion, test ibuprofen again
curl -X POST http://localhost:8001/v1/certify \
  -H "Content-Type: application/json" \
  -H "X-API-Key: tl-dev-key-2026" \
  -d '{"claim": "The maximum daily dose of ibuprofen is 3200mg for adults", "domain": "pharma"}'
```

---

## Decision Point

**Question**: Do you want to:
1. **Fix data gaps first** (1-2 days) then start UI → RECOMMENDED
2. **Start UI now** with current data (will have gaps) → FASTER but incomplete
3. **Do full production prep** (2-3 weeks) then launch → BEST but slower

Let me know your choice and I'll provide the exact next steps!
