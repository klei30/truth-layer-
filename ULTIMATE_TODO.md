# TruthLayer ULTIMATE TODO LIST
**Created:** 2026-01-21
**Status:** Phase 4 Complete, Entering Phase 5-6

---

## Current State Summary

| Component | Status | Notes |
|-----------|--------|-------|
| Core Verification Engine | 100% | HalluGraph, Cleanlab, pgvector |
| Expert Review System | 100% | Argilla + Temporal |
| API Endpoints | 100% | 10 routers, 25+ endpoints |
| Database | 100% | 6,287 FDA facts |
| Data Pipeline | 85% | Scheduler + Airbyte ready |
| Prometheus Metrics | 100% | /metrics endpoint |
| Webhooks | 100% | Event notifications |
| Batch Certification | 100% | Concurrent processing |
| Test Suite | 100% | 22 tests passing |

---

## PRIORITY 1: Customer Portal (Your Big Feature)

### 1.1 Frontend Dashboard (React/Next.js)
- [ ] Set up Next.js project with TypeScript
- [ ] Create landing page with value proposition
- [ ] Build login/signup pages
- [ ] Create dashboard layout with sidebar navigation
- [ ] Design responsive UI (desktop + mobile)

### 1.2 User Authentication System
- [ ] Implement email/password authentication
- [ ] Add OAuth providers (Google, GitHub)
- [ ] Set up JWT token management
- [ ] Create password reset flow
- [ ] Add email verification
- [ ] Implement session management

### 1.3 Self-Service API Key Management
- [ ] Create API key generation UI
- [ ] Display API keys securely (show once, then masked)
- [ ] Add key rotation functionality
- [ ] Implement key revocation
- [ ] Add key naming/labeling
- [ ] Show key creation timestamps

### 1.4 Usage Tracking Dashboard
- [ ] Real-time API call counter
- [ ] Daily/weekly/monthly usage charts (Chart.js or Recharts)
- [ ] Certification success/failure breakdown
- [ ] Average latency metrics
- [ ] Usage by endpoint breakdown
- [ ] Export usage reports (CSV/PDF)

### 1.5 Billing & Subscription Management
- [ ] Stripe integration for payments
- [ ] Tier selection (Starter/Growth/Enterprise)
- [ ] Usage limits display with warnings
- [ ] Invoice history
- [ ] Upgrade/downgrade flow
- [ ] Payment method management

### 1.6 Admin Panel
- [ ] User management (list, search, suspend)
- [ ] API key overview across all users
- [ ] System health dashboard
- [ ] Manual certificate issuance
- [ ] Expert task assignment
- [ ] Audit log viewer

### Backend for Portal
- [ ] Create `/v1/users` endpoints (register, login, profile)
- [ ] Create `/v1/billing` endpoints (plans, subscriptions, invoices)
- [ ] Extend `/v1/api-keys` with user ownership
- [ ] Add `/v1/usage` endpoints (stats, history, export)
- [ ] Add `/v1/admin` endpoints (user management, system stats)
- [ ] Implement rate limiting per user tier

---

## PRIORITY 2: Observability & Monitoring

### 2.1 Grafana Dashboards
- [ ] Deploy Grafana container
- [ ] Connect to Prometheus data source
- [ ] Create API performance dashboard
  - Request rate
  - Latency histograms (p50, p95, p99)
  - Error rates
- [ ] Create certification metrics dashboard
  - Certifications per hour/day
  - Verdicts breakdown (certified/rejected/pending)
  - Average confidence scores
  - EG/RP score distributions
- [ ] Create database metrics dashboard
  - Facts count over time
  - Query performance
  - Connection pool stats
- [ ] Create ingestion monitoring dashboard
  - Records ingested
  - Sync status
  - Data freshness

### 2.2 Alerting System
- [ ] Set up Prometheus AlertManager
- [ ] Configure email notifications
- [ ] Add Slack webhook integration
- [ ] Create alerts for:
  - API error rate > 5%
  - Latency p95 > 500ms
  - Ingestion failures
  - Database connection issues
  - Expert task backlog > 50
  - Certificate issuance failures

---

## PRIORITY 3: Data Expansion

### 3.1 More Drug Coverage
- [ ] Ingest top 100 most prescribed drugs:
  - Acetaminophen
  - Aspirin
  - Metformin
  - Lisinopril
  - Atorvastatin
  - Amlodipine
  - Metoprolol
  - Omeprazole
  - Losartan
  - Gabapentin
  - (+ 90 more)
- [ ] Add OTC medications
- [ ] Include pediatric medications
- [ ] Add controlled substances (with appropriate handling)

### 3.2 Additional Data Sources
- [ ] **PubMed Integration**
  - Build PubMed connector
  - Extract drug-related abstracts
  - Link citations to facts
- [ ] **DrugBank Integration**
  - API connector for DrugBank
  - Extract drug interactions
  - Add pharmacokinetics data
- [ ] **ClinicalTrials.gov**
  - Connector for clinical trial data
  - Link evidence to active trials
- [ ] **DailyMed**
  - SPL label documents
  - Package inserts

### 3.3 Data Quality
- [ ] Set up Great Expectations formal project
- [ ] Create data profiling reports
- [ ] Add data freshness monitoring
- [ ] Implement deduplication
- [ ] Add fact versioning

---

## PRIORITY 4: Production Infrastructure

### 4.1 Docker & Deployment
- [ ] Create production Dockerfile
- [ ] Set up docker-compose.prod.yml
- [ ] Configure environment variables management
- [ ] Set up secrets management (AWS Secrets Manager / Vault)
- [ ] Create Kubernetes manifests (optional)
- [ ] Set up load balancer configuration

### 4.2 CI/CD Pipeline
- [ ] Set up GitHub Actions workflow
- [ ] Add automated testing on PR
- [ ] Add linting (ruff, mypy)
- [ ] Add security scanning (bandit, safety)
- [ ] Automate Docker image builds
- [ ] Set up staging environment
- [ ] Configure production deployment

### 4.3 Performance Optimization
- [ ] Load test with k6 or locust
- [ ] Target: <200ms p95 latency
- [ ] Optimize database queries
- [ ] Add connection pooling tuning
- [ ] Implement result caching
- [ ] Add CDN for static assets

### 4.4 Security Hardening
- [ ] Security audit of all endpoints
- [ ] Penetration testing
- [ ] Input validation review
- [ ] SQL injection prevention audit
- [ ] Rate limiting hardening
- [ ] Add request signing for webhooks
- [ ] Implement API versioning strategy
- [ ] Add CORS configuration for production

---

## PRIORITY 5: Advanced Features

### 5.1 AI Model Passport
- [ ] Implement Passport-compliant metadata export
- [ ] Add model lineage tracking
- [ ] Create verification history
- [ ] Generate portable certificates
- [ ] Add QR code verification

### 5.2 DVC Dataset Versioning
- [ ] Initialize DVC in repository
- [ ] Configure remote storage (S3/GCS)
- [ ] Version fact database snapshots
- [ ] Track embedding model versions
- [ ] Create reproducibility workflows

### 5.3 Multi-Domain Support
- [ ] Add legal domain schema
- [ ] Add financial domain schema
- [ ] Create domain-specific validation rules
- [ ] Build domain expert routing
- [ ] Add domain-specific knowledge graphs

---

## PRIORITY 6: Demo & Launch

### 6.1 LLM Hallucination Demo
- [ ] Create demo script testing 1000+ facts
- [ ] Generate hallucination error report
- [ ] Build comparison dashboard (with vs without TruthLayer)
- [ ] Create video demo
- [ ] Prepare live demo environment

### 6.2 Sales & Marketing Materials
- [ ] Create pitch deck (10-15 slides)
- [ ] Write one-pager
- [ ] Create case study template
- [ ] Build ROI calculator
- [ ] Create API documentation site
- [ ] Write getting started guide

### 6.3 Launch Preparation
- [ ] Set up production environment
- [ ] Configure monitoring & alerting
- [ ] Create support documentation
- [ ] Set up customer support channel
- [ ] Plan soft launch (beta customers)
- [ ] Prepare for 10+ discovery calls

---

## Execution Timeline

### Week 1-2: Customer Portal Foundation
- User auth system
- Basic dashboard UI
- API key management

### Week 3-4: Portal Features
- Usage tracking
- Billing integration
- Admin panel

### Week 5-6: Observability
- Grafana dashboards
- Alerting system
- Performance optimization

### Week 7-8: Data Expansion
- Top 100 drugs
- PubMed/DrugBank connectors
- Data quality improvements

### Week 9-10: Production Hardening
- Docker/Kubernetes setup
- CI/CD pipeline
- Security audit

### Week 11-12: Launch
- LLM hallucination demo
- Sales materials
- Beta customer onboarding

---

## Technology Stack for Customer Portal

### Frontend
```
- Framework: Next.js 14 (App Router)
- Language: TypeScript
- UI Library: Tailwind CSS + shadcn/ui
- Charts: Recharts or Chart.js
- State: React Query + Zustand
- Forms: React Hook Form + Zod
```

### Backend Additions
```
- Auth: JWT + OAuth2 (python-jose, authlib)
- Payments: Stripe SDK
- Email: SendGrid or AWS SES
- Background Jobs: Celery or existing Temporal
```

### Database Extensions
```sql
-- Users table
CREATE TABLE users (
    id UUID PRIMARY KEY,
    email TEXT UNIQUE NOT NULL,
    password_hash TEXT,
    name TEXT,
    company TEXT,
    tier TEXT DEFAULT 'starter',
    email_verified BOOLEAN DEFAULT FALSE,
    created_at TIMESTAMP DEFAULT NOW()
);

-- API Keys (enhanced)
CREATE TABLE api_keys (
    id UUID PRIMARY KEY,
    user_id UUID REFERENCES users(id),
    key_hash TEXT NOT NULL,
    key_prefix TEXT NOT NULL,  -- First 8 chars for display
    name TEXT,
    last_used_at TIMESTAMP,
    expires_at TIMESTAMP,
    created_at TIMESTAMP DEFAULT NOW()
);

-- Usage Records
CREATE TABLE usage_records (
    id UUID PRIMARY KEY,
    user_id UUID REFERENCES users(id),
    api_key_id UUID REFERENCES api_keys(id),
    endpoint TEXT NOT NULL,
    method TEXT NOT NULL,
    status_code INTEGER,
    latency_ms INTEGER,
    timestamp TIMESTAMP DEFAULT NOW()
);

-- Subscriptions
CREATE TABLE subscriptions (
    id UUID PRIMARY KEY,
    user_id UUID REFERENCES users(id),
    stripe_subscription_id TEXT,
    tier TEXT NOT NULL,
    status TEXT DEFAULT 'active',
    current_period_start TIMESTAMP,
    current_period_end TIMESTAMP,
    created_at TIMESTAMP DEFAULT NOW()
);
```

---

## Quick Wins (Can Do Today)

1. [ ] Create `/v1/users/register` endpoint
2. [ ] Create `/v1/users/login` endpoint
3. [ ] Create `/v1/usage/stats` endpoint
4. [ ] Set up Grafana container in docker-compose
5. [ ] Run full drug ingestion with scheduler

---

## Success Metrics

| Metric | Target | Deadline |
|--------|--------|----------|
| Customer portal MVP | Functional | Week 4 |
| 100+ drugs in database | 100 | Week 8 |
| Grafana dashboards | 4 dashboards | Week 6 |
| Beta customers | 5 | Week 12 |
| API latency p95 | <200ms | Week 10 |
| Test coverage | >85% | Week 10 |

---

**This is your roadmap to a production-ready, revenue-generating AI verification platform.**
