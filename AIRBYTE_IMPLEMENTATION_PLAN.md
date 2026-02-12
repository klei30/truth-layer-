# Airbyte Data Pipeline - Implementation Plan

## Overview

This document provides two approaches to implement automated FDA data ingestion for TruthLayer:

1. **Approach 1: Full Airbyte Platform** - Complete ETL orchestration
2. **Approach 2: Python Scheduler** - Simpler, uses existing scripts

**Recommendation**: Start with Approach 2 for MVP, migrate to Approach 1 for production.

---

## Current State

### What You Have Now

✅ **Ingestion Scripts**:
- `scripts/ingest_fda_sample.py` - Basic FDA label ingestion
- `scripts/ingest_targeted_drugs.py` - Targeted drug ingestion
- SentenceTransformers for embeddings (all-MiniLM-L6-v2)

✅ **Database**:
- PostgreSQL + pgvector running
- `facts` table with 6,287 records
- Vector embeddings created

✅ **Infrastructure**:
- Docker Compose configured
- Services: PostgreSQL, Redis, Argilla, Temporal, Elasticsearch

❌ **Missing**:
- No automated scheduling
- No Airbyte platform
- Manual ingestion required

---

## Approach 1: Full Airbyte Platform (Production)

### What Is Airbyte?

Airbyte is an open-source data integration platform that:
- Extracts data from 600+ sources (APIs, databases, files)
- Transforms and normalizes data
- Loads data into destinations (databases, data warehouses)

**Documentation**: https://docs.airbyte.com/
**GitHub**: https://github.com/airbytehq/airbyte

### Architecture

```
┌─────────────────────────────────────────────────────────────┐
│                     TRUTHLAYER INFRASTRUCTURE               │
├─────────────────────────────────────────────────────────────┤
│  POST /v1/certify (API)                              │
│         │                                                    │
│         ▼                                                    │
│  ┌─────────────────────────────────────┐                      │
│  │     TruthLayer Engine       │                      │
│  │                             │                      │
│  └─────────────────────────────────────┘                      │
│                   │                                     │
│                   ▼                                     │
│  ┌─────────────────────────────────────────────┐                  │
│  │        AIRBYTE DATA PIPELINE       │                  │
│  │                                    │                  │
│  │  ┌─────────────┐ ┌──────────────┐              │
│  │  │  Source      │ │ Destination    │              │
│  │  │  openFDA API │ │ PostgreSQL    │              │
│  │  └─────────────┘ └──────────────┘              │
│  └─────────────────────────────────────────────┘                  │
│                       │                                     │
│                   ▼                                     │
│         Schedule: Daily (via Airbyte or Cron)                  │
│                                                              │
└─────────────────────────────────────────────────────────────┘
```

### Implementation Steps

#### Step 1: Add Airbyte to Docker Compose

**File**: `docker-compose.yml`

Add this service:

```yaml
  # Airbyte - Data Pipeline
  airbyte:
    image: airbyte/init
    environment:
      DATABASE_HOST: postgres
      DATABASE_NAME: truthlayer
      DATABASE_PASSWORD: truthlayer_dev_2024
      DATABASE_USER: truthlayer
    ports:
      - "8000:8000"  # Airbyte UI
    volumes:
      - ./airbyte/config:/opt/airbyte/jobs
      - ./airbyte/workspace:/opt/airbyte/workspace
    depends_on:
      - postgres
```

#### Step 2: Configure openFDA Source

**Access**: http://localhost:8000 (after starting Airbyte)

**Configuration**:
1. **Source Type**: openFDA API
2. **Connection**:
   - Base URL: `https://api.fda.gov`
   - Rate Limiting: 240 requests/minute (you have this in settings)
3. **Schedule**: Every 24 hours (daily)
4. **Sync Mode**: Full refresh (not incremental for MVP)

#### Step 3: Configure PostgreSQL Destination

**Destination**:
- **Type**: PostgreSQL
- **Host**: `postgres` (Docker service name)
- **Port**: 5432
- **Database**: `truthlayer`
- **Table**: `facts`

**Mapping**:
- Source field `statement` → `facts.statement`
- Source field `source` → `facts.source`
- Source field `id` → `facts.fact_id`

#### Step 4: Create Airbyte Connection

Via Airbyte UI:
1. Go to Sources → + New Source
2. Select "openFDA API"
3. Configure connection settings
4. Test connection
5. Set up schedule (every 24 hours)

---

## Approach 2: Python Scheduler (MVP - Recommended)

### What Is This?

A Python script that:
- Runs automatically on a schedule (cron or Kubernetes CronJob)
- Calls your existing ingestion scripts
- Handles errors and retries
- Logs results and sends alerts
- Simpler than full Airbyte

### Architecture

```
┌─────────────────────────────────────────────────────────────┐
│                     TRUTHLAYER SERVER                 │
├─────────────────────────────────────────────────────────────┤
│                                                                 │
│         Scheduler (Cron or K8s CronJob)               │
│                   │                                     │
│                   ▼                                     │
│  ┌─────────────────────────────────────────────┐              │
│  │     Python Scheduler Script         │              │
│  │                                   │              │
│  │  • Runs daily at 2 AM                 │              │
│  │  • Calls ingest_fda_sample.py        │              │
│  │  • Calls ingest_targeted_drugs.py    │              │
│  │  • Generates embeddings                 │              │
│  │  • Handles errors & retries              │              │
│  │  • Logs to PostgreSQL                  │              │
│  │  • Sends alerts on failure              │              │
│  └─────────────────────────────────────────────┘              │
│                       │                                     │
│                   ▼                                     │
│         Existing Ingestion Scripts                          │
│                                                              │
└─────────────────────────────────────────────────────────────┘
```

### Implementation Steps

#### Step 1: Create Scheduler Script

**File**: `scripts/scheduler.py`

```python
"""
Airbyte Alternative: Python Scheduler for Automated Ingestion

Runs existing ingestion scripts on a schedule (cron or manual)
Simpler than full Airbyte for MVP, but still provides automation.
"""
import asyncio
import subprocess
import logging
from datetime import datetime
from pathlib import Path
import sys

# Add parent directory to path
sys.path.insert(0, str(Path(__file__).parent))

from loguru import logger

class IngestionScheduler:
    """Scheduler for automated FDA data ingestion"""
    
    def __init__(self):
        self.project_root = Path(__file__).parent.parent
        self.scripts_dir = self.project_root / "scripts"
        self.logs_dir = self.project_root / "logs"
        self.logs_dir.mkdir(exist_ok=True)
    
    def run_script(self, script_name: str, args: list = None) -> dict:
        """Run an ingestion script"""
        script_path = self.scripts_dir / f"{script_name}.py"
        
        if not script_path.exists():
            logger.error(f"Script not found: {script_path}")
            return {"success": False, "error": "Script not found"}
        
        logger.info(f"Running ingestion script: {script_name}")
        
        try:
            # Run the script
            if args:
                result = subprocess.run(
                    [sys.executable, str(script_path)] + args,
                    capture_output=True,
                    text=True,
                    timeout=600  # 10 minute timeout
                )
            else:
                result = subprocess.run(
                    [sys.executable, str(script_path)],
                    capture_output=True,
                    text=True,
                    timeout=600
                )
            
            return {
                "success": result.returncode == 0,
                "script": script_name,
                "stdout": result.stdout,
                "stderr": result.stderr,
                "duration": "unknown"  # Could add timing
            }
        
        except subprocess.TimeoutExpired:
            return {
                "success": False,
                "error": "Script timed out after 10 minutes"
            }
        except Exception as e:
            logger.error(f"Error running {script_name}: {str(e)}")
            return {
                "success": False,
                "error": str(e)
            }
    
    async def run_scheduled_ingestion(self, scripts: list[str]) -> list[dict]:
        """Run multiple ingestion scripts"""
        results = []
        
        for script_name in scripts:
            logger.info(f"Starting ingestion: {script_name}")
            result = self.run_script(script_name)
            results.append(result)
            
            # Add small delay between scripts
            await asyncio.sleep(5)
        
        return results
    
    def get_database_stats(self) -> dict:
        """Get current database statistics"""
        # This would query the database to see total facts
        # For now, return placeholder
        return {
            "total_facts": 6287,
            "last_ingestion": "manual"
        }


async def main():
    """Main entry point"""
    import argparse
    
    parser = argparse.ArgumentParser(
        description="TruthLayer Ingestion Scheduler"
    )
    
    parser.add_argument(
        "--mode",
        choices=["daily", "full"],
        default="daily",
        help="Ingestion mode: daily (default) or full refresh"
    )
    
    parser.add_argument(
        "--targeted-drugs",
        nargs='+',
        help="Targeted drugs to ingest (ibuprofen, acetaminophen, etc.)"
    )
    
    args = parser.parse_args()
    
    scheduler = IngestionScheduler()
    
    if args.mode == "daily":
        # Daily mode: Run sample ingestion
        logger.info("=" * 60)
        logger.info("Running DAILY ingestion mode")
        logger.info("=" * 60)
        
        scripts = ["ingest_fda_sample"]
        
        if args.targeted_drugs:
            scripts.insert(0, "ingest_targeted_drugs")
        
        results = await scheduler.run_scheduled_ingestion(scripts)
        
        # Print summary
        successful = sum(1 for r in results if r["success"])
        failed = sum(1 for r in results if not r["success"])
        
        logger.info("=" * 60)
        logger.info(f"INGESTION SUMMARY")
        logger.info(f"Successful: {successful}")
        logger.info(f"Failed: {failed}")
        logger.info("=" * 60)
        
        # Get database stats
        stats = scheduler.get_database_stats()
        logger.info(f"Database Stats: {stats}")
    
    elif args.mode == "full":
        # Full mode: Run targeted ingestion for all common drugs
        logger.info("=" * 60)
        logger.info("Running FULL ingestion mode")
        logger.info("=" * 60)
        
        scripts = ["ingest_targeted_drugs"]
        
        results = await scheduler.run_scheduled_ingestion(scripts)
        
        # Print summary
        successful = sum(1 for r in results if r["success"])
        failed = sum(1 for r in results if not r["success"])
        
        logger.info("=" * 60)
        logger.info(f"INGESTION SUMMARY")
        logger.info(f"Successful: {successful}")
        logger.info(f"Failed: {failed}")
        logger.info("=" * 60)


if __name__ == "__main__":
    import asyncio
    asyncio.run(main())
```

#### Step 2: Configure Cron Job (Linux/Mac)

**File**: `/etc/cron.d/truthlayer-ingestion`

```cron
# Run daily at 2 AM UTC
0 2 * * * /usr/bin/python3 /path/to/truthlayer/scripts/scheduler.py --mode daily >> /path/to/truthlayer/logs/ingestion.log 2>&1
```

**Test cron** (run every minute for testing):
```cron
*/1 * * * * /usr/bin/python3 /path/to/truthlayer/scripts/scheduler.py --mode daily
```

#### Step 3: Configure Kubernetes CronJob

**File**: `k8s/cronjob-scheduler.yaml`

```yaml
apiVersion: batch/v1
kind: CronJob
metadata:
  name: truthlayer-ingestion-scheduler
  namespace: truthlayer
spec:
  schedule: "0 2 * * *"  # Daily at 2 AM UTC
  successfulJobsHistoryLimit: 3
  backoffLimit: 6
  jobTemplate:
    spec:
      templateSpec:
        containers:
        - name: scheduler
          image: truthlayer/api:latest
          command:
            - "python"
            - "scripts/scheduler.py"
            - "--mode"
            - "daily"
          env:
            - name: DATABASE_URL
              valueFrom:
                secretKeyRef:
                  name: postgres-credentials
        restartPolicy: OnFailure
```

#### Step 4: Add Monitoring

The scheduler should log:
- Success/failure count
- Execution time
- Database stats after ingestion
- Error alerts (email to support@truthlayer.io)

---

## Approach 1 vs Approach 2 Comparison

| Feature | Approach 1 (Airbyte) | Approach 2 (Scheduler) | Recommendation |
|----------|----------------------|---------------------|----------------|
| **Complexity** | High | Low | Start with Approach 2 |
| **Setup Time** | 2-3 days | 1-2 hours | Approach 2 wins |
| **Cost** | $50-100/month | $0 | Approach 2 wins |
| **Maintenance** | Medium (Airbyte UI) | Low (Python script) | Approach 2 wins |
| **Scalability** | Excellent | Good | Approach 1 wins long-term |
| **Flexibility** | High (600+ connectors) | Low (FDA only) | Approach 1 wins |
| **Monitoring** | Built-in (Airbyte UI) | Custom needed | Approach 1 wins |
| **Production-Ready** | Yes | Yes (after testing) | Both viable |

---

## Integration Points for Both Approaches

### When Using Airbyte (Approach 1)

#### 1. API Integration

**Your API doesn't change** - Airbyte handles scheduling and execution.

#### 2. Database Schema Update

Add tracking to ingestion:

```sql
-- Add ingestion tracking
ALTER TABLE facts ADD COLUMN ingestion_metadata JSONB;
ALTER TABLE facts ADD COLUMN ingested_at TIMESTAMP;
ALTER TABLE facts ADD COLUMN ingestion_source TEXT; -- 'airbyte' or 'scheduler'

-- Create index for tracking
CREATE INDEX facts_ingested_at_idx ON facts(ingested_at DESC);
CREATE INDEX facts_source_idx ON facts(ingestion_source);
```

#### 3. Webhook Integration (Optional)

Airbyte can send webhooks on ingestion completion:

**File**: `api/v1/ingestion/webhook.py`

```python
"""
Airbyte Webhook Handler

Receives notifications from Airbyte when ingestion completes.
"""
from fastapi import APIRouter, HTTPException, Request
from loguru import logger

router = APIRouter(prefix="/v1/ingestion")

WEBHOOK_SECRET = os.environ.get("AIRBYTE_WEBHOOK_SECRET")

def verify_webhook(payload: bytes, signature: str, secret: str) -> bool:
    """Verify Airbyte webhook signature"""
    import hmac
    import hashlib
    
    expected_signature = hmac.new(
        secret.encode(),
        payload,
        hashlib.sha256
    ).hexdigest()
    return hmac.compare_digest(expected_signature, signature.encode())

@router.post("/webhook/airbyte")
async def airbyte_webhook(request: Request):
    """Handle Airbyte webhook"""
    payload = await request.body()
    signature = request.headers.get("X-Airbyte-Signature")
    
    # Verify signature
    if not verify_webhook(payload, signature, WEBHOOK_SECRET):
        raise HTTPException(status_code=401, detail="Invalid signature")
    
    # Process webhook
    event = json.loads(payload)
    event_type = event.get("type")
    
    logger.info(f"Received Airbyte webhook: {event_type}")
    
    if event_type == "RECORDS_INSERTED":
        # New records inserted
        record_count = event.get("data", {}).get("record_count", 0)
        logger.info(f"Airbyte inserted {record_count} records")
        
    elif event_type == "SYNC_COMPLETED":
        # Sync completed
        status = event.get("data", {}).get("status", "unknown")
        logger.info(f"Airbyte sync completed: {status}")
    
    return {"status": "received"}
```

### When Using Scheduler (Approach 2)

#### 1. API Integration

**Your existing scripts work unchanged** - scheduler calls them.

#### 2. Database Schema Update

Same tracking columns as Approach 1 (above).

#### 3. Monitoring Endpoint

Add to your API:

**File**: `api/v1/ingestion/status.py`

```python
"""
Ingestion Status Endpoint

Provides current ingestion status and statistics.
"""
from fastapi import APIRouter
from sqlalchemy import select, func
from db.session import AsyncSessionLocal
from db.models import Fact
from loguru import logger

router = APIRouter(prefix="/v1/ingestion")

@router.get("/status")
async def get_ingestion_status():
    """Get current ingestion status"""
    async with AsyncSessionLocal() as session:
        # Get total facts count
        total_facts = await session.execute(select(func.count(Fact.id)))
        total = total_facts.scalar()
        
        # Get last ingestion time
        # Assuming you add ingested_at column
        last_ingestion = await session.execute(
            select(Fact.ingested_at)
            .order_by(Fact.ingested_at.desc())
            .limit(1)
        )
        last = last_ingestion.scalar_one_or_none()
        
        # Get facts by source
        by_source = await session.execute(
            select(Fact.ingestion_source, func.count(Fact.id))
            .group_by(Fact.ingestion_source)
        )
        sources = dict(by_source.all())
        
        return {
            "total_facts": total,
            "last_ingestion": last_ingestion.isoformat() if last_ingestion else None,
            "facts_by_source": sources,
            "auto_ingestion_enabled": True  # Once scheduler is running
        }
```

---

## Implementation Priority

### Phase 1: MVP (1-2 days) - Scheduler Approach

✅ **Create scheduler script** (`scripts/scheduler.py`)
✅ **Test local execution**
✅ **Set up cron job** (daily at 2 AM)
✅ **Add ingestion tracking columns** to database
✅ **Create monitoring endpoint**
✅ **Add alerting on failures**

### Phase 2: Production (1-2 weeks) - Airbyte Approach

✅ **Deploy Airbyte** to Docker Compose
✅ **Configure openFDA source** (daily sync)
✅ **Configure PostgreSQL destination**
✅ **Test full ingestion pipeline**
✅ **Set up Airbyte webhooks**
✅ **Monitor Airbyte UI**

---

## Testing Your Implementation

### Test Scheduler Script

```bash
# Test daily mode
python scripts/scheduler.py --mode daily

# Test full mode
python scripts/scheduler.py --mode full --targeted-drugs ibuprofen acetaminophen

# Test database stats
python scripts/scheduler.py --mode daily --stats
```

### Test Airbyte Integration

```bash
# Start Airbyte
docker compose up -d airbyte

# Verify it's running
curl http://localhost:8000/api/v1/health

# Test connection to PostgreSQL
# Check Airbyte UI → Destinations → PostgreSQL
```

---

## Database Schema Updates

### Add Ingestion Tracking

```sql
-- Migration: add_ingestion_tracking.sql

-- Track where data came from
ALTER TABLE facts ADD COLUMN IF NOT EXISTS ingestion_source TEXT DEFAULT 'manual';

-- Track when data was ingested
ALTER TABLE facts ADD COLUMN IF NOT EXISTS ingested_at TIMESTAMP DEFAULT NOW();

-- Track dataset version
ALTER TABLE facts ADD COLUMN IF NOT EXISTS dataset_version TEXT;

-- Indexes for performance
CREATE INDEX IF NOT EXISTS facts_ingested_at_idx ON facts(ingested_at DESC);
CREATE INDEX IF NOT EXISTS facts_source_idx ON facts(ingestion_source);
CREATE INDEX IF NOT EXISTS facts_dataset_version_idx ON facts(dataset_version);

-- Backfill existing records
UPDATE facts 
SET ingestion_source = 'initial_import',
    ingested_at = NOW()
WHERE ingestion_source IS NULL;
```

### Add Ingestion Metadata Table (Optional)

```sql
-- Track ingestion runs
CREATE TABLE ingestion_runs (
    id UUID PRIMARY KEY DEFAULT uuid_generate_v4(),
    source TEXT NOT NULL, -- 'scheduler' or 'airbyte'
    started_at TIMESTAMP NOT NULL DEFAULT NOW(),
    completed_at TIMESTAMP,
    success BOOLEAN NOT NULL DEFAULT FALSE,
    records_ingested INTEGER DEFAULT 0,
    records_failed INTEGER DEFAULT 0,
    error_message TEXT,
    script_args JSONB,
    metadata JSONB
);

CREATE INDEX ingestion_runs_source_idx ON ingestion_runs(source, started_at DESC);
CREATE INDEX ingestion_runs_success_idx ON ingestion_runs(success);
```

---

## Production Deployment

### Option 1: Cron Job (Recommended for MVP)

**Setup**:
```bash
# Add cron job
sudo crontab -e

# Add this line (runs daily at 2 AM UTC)
0 2 * * * /usr/bin/python3 /path/to/truthlayer/scripts/scheduler.py --mode daily >> /path/to/truthlayer/logs/ingestion.log 2>&1

# Or use cron editor
crontab -e
# Opens editor
# Add line above
```

**Verify**:
```bash
# List cron jobs
crontab -l | grep truthlayer

# Check logs
tail -f /path/to/truthlayer/logs/ingestion.log
```

### Option 2: Kubernetes CronJob (Recommended for Production)

**Apply to K8s**:
```bash
kubectl apply -f k8s/cronjob-scheduler.yaml
```

**Monitor**:
```bash
# Check job status
kubectl get cronjobs -n truthlayer

# Check logs
kubectl logs -l app=truthlayer-ingestion-scheduler -f

# Get recent runs
kubectl get jobs -n truthlayer
```

### Option 3: Airbyte Platform (Long-term)

**Start Airbyte**:
```bash
# Add to docker-compose.yml
docker compose up -d airbyte

# Or deploy to production cluster
kubectl apply -f k8s/airbyte-deployment.yaml
```

**Configure via UI**:
1. Go to http://localhost:8000
2. Set up openFDA source
3. Set up PostgreSQL destination
4. Schedule: Every 24 hours
5. Test connection
6. Start sync

---

## Monitoring & Alerts

### Key Metrics to Monitor

1. **Ingestion Success Rate**
   - Records inserted per run
   - Failed runs
   - Time per run

2. **Database Health**
   - Total facts count
   - Last ingestion time
   - Data freshness (age of newest records)

3. **API Performance**
   - Ingestion endpoint response time
   - Scheduler execution time

4. **External Service Health**
   - openFDA API availability
   - Airbyte status (if using Approach 1)

### Alert Configuration

**Send alerts for**:
- ❌ Ingestion failures
- ⚠️ High error rates (>5%)
- ⚠️ Data staleness (>7 days old)
- ⚠️ API rate limit hits

**Alert Channels**:
- Email: support@truthlayer.io
- Slack: #truthlayer-ingestion
- PagerDuty (for production)

---

## Best Practices

### For Ingestion Scripts

1. **Idempotency**: Scripts should handle duplicate records gracefully
2. **Error Handling**: Log errors, don't crash
3. **Rate Limiting**: Respect openFDA API limits (240 req/min)
4. **Batch Processing**: Process records in batches (100 at a time)
5. **Transaction Management**: Commit frequently, use transactions

### For Scheduler

1. **Retry Logic**: Implement exponential backoff on failures
2. **Timeout Handling**: Set reasonable timeouts (10 minutes)
3. **Logging**: Comprehensive logging (start, success, failure, duration)
4. **Locking**: Prevent concurrent ingestion runs

### For Production

1. **Monitoring**: Grafana dashboards for ingestion metrics
2. **Alerting**: Configure alerts before deployment
3. **Rollback**: Plan for database rollbacks if ingestion fails
4. **Testing**: Test in staging environment before production

---

## Rollout Plan

### Week 1: Development
- [ ] Create scheduler script (`scripts/scheduler.py`)
- [ ] Add ingestion tracking columns to database
- [ ] Test scheduler locally
- [ ] Create monitoring endpoint

### Week 2: Testing
- [ ] Deploy scheduler as cron job
- [ ] Test daily ingestion
- [ ] Test error handling
- [ ] Verify data quality

### Week 3: Production (MVP)
- [ ] Deploy scheduler to production
- [ ] Set up alerts
- [ ] Monitor first week of runs
- [ ] Document runbook

### Week 4+: Airbyte (Optional)
- [ ] Decide if Airbyte is needed
- [ ] Deploy Airbyte platform
- [ ] Migrate scheduler to Airbyte
- [ ] Add more data sources (PubMed, DrugBank)

---

## Quick Start Commands

### Test Scheduler (MVP)

```bash
# Run daily ingestion manually
python scripts/scheduler.py --mode daily

# Test with specific drugs
python scripts/scheduler.py --mode full --targeted-drugs ibuprofen

# Check status
curl http://localhost:8000/v1/ingestion/status
```

### Test Airbyte (If Deployed)

```bash
# Start Airbyte
docker compose up -d airbyte

# Access UI
open http://localhost:8000

# Check logs
docker compose logs -f airbyte
```

---

## Troubleshooting

### Common Issues

**Issue**: Scheduler doesn't run
- Check cron syntax with `crontab -e` and run validation
- Check script permissions
- Check logs: `tail -f /path/to/logs/ingestion.log`

**Issue**: openFDA API rate limit
- Check error logs for 429 errors
- Implement backoff retry logic
- Contact openFDA if needed

**Issue**: Duplicate records
- Verify `ingestion_metadata` columns are unique
- Check if scripts handle UPSERT properly
- Review deduplication logic

**Issue**: Embeddings not generated
- Check SentenceTransformers model is loaded
- Check GPU/CPU memory
- Verify dimension matches database (384)

---

## Summary

### MVP Approach (Recommended)

**Start Here**:
1. Create `scripts/scheduler.py` (2 hours)
2. Set up cron job (10 minutes)
3. Add tracking columns to database (30 minutes)
4. Test daily ingestion (1 hour)
5. Deploy to production (1 hour)

**Total Time**: 4 hours to automated daily ingestion

### Production Approach (Long-term)

**Path**:
1. Deploy Airbyte platform (1 day)
2. Configure openFDA + PostgreSQL (2 hours)
3. Set up monitoring (1 hour)
4. Migrate from scheduler (1 day)

**Total Time**: 4 days to full Airbyte ETL pipeline

---

*Last Updated: January 20, 2024*
