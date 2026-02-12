# Airbyte Quick Start Guide

## Quick Start: Scheduler Approach (Recommended for MVP)

This is the fastest way to get automated ingestion running.

### Step 1: Test Scheduler Script

```bash
# Test daily mode
python scripts/scheduler.py --mode daily

# Test full mode
python scripts/scheduler.py --mode full --targeted-drugs ibuprofen acetaminophen

# Check stats only
python scripts/scheduler.py --mode stats

# Dry run (see what would happen)
python scripts/scheduler.py --mode daily --dry-run
```

### Step 2: Set Up Cron Job

```bash
# Edit crontab
crontab -e

# Add this line (runs daily at 2 AM UTC)
0 2 * * * /usr/bin/python3 /path/to/truthlayer/scripts/scheduler.py --mode daily >> /path/to/truthlayer/logs/ingestion.log 2>&1

# Save and exit
```

### Step 3: Verify Ingestion

```bash
# Check logs
tail -f /path/to/truthlayer/logs/ingestion.log

# Check database stats
curl http://localhost:8000/v1/ingestion/status
```

---

## Quick Start: Airbyte Platform (For Production)

### Step 1: Create Airbyte Directories

```bash
# Create Airbyte config and workspace directories
mkdir -p airbyte/config airbyte/workspace
```

### Step 2: Start Airbyte

```bash
# Start Airbyte with other services
docker compose up -d airbyte

# Check it's running
docker compose ps | grep airbyte
```

### Step 3: Configure openFDA Source

1. Go to Airbyte UI: http://localhost:8000
2. Click "Sources" → "+ New Source"
3. Select "openFDA API"
4. Configure:
   - Connection Name: FDA Drug Labels
   - Base URL: `https://api.fda.gov`
   - Rate Limit: 240 requests/minute
5. Click "Check connection"
6. Click "Set up source"
7. Schedule: Every 24 hours at 2 AM UTC
8. Click "Set up destination"

### Step 4: Configure PostgreSQL Destination

1. Go to Airbyte UI
2. Click "Destinations" → "+ New Destination"
3. Select "PostgreSQL"
4. Configure:
   - Host: `postgres`
   - Port: `5432`
   - Database: `truthlayer`
   - Username: `truthlayer`
   - Password: `truthlayer_dev_2024`
5. Click "Check connection"
6. Select tables:
   - Schema: `public`
   - Table: `facts`
   - Mapping:
     - `statement` → `statement`
     - `source` → `source`
     - `source_version` → `source_version`
     - `drug_name` → `drug_name`
     - `category` → `category`
7. Click "Set up destination"

### Step 5: Start Connection

1. Go to Airbyte UI
2. Click "Connections"
3. Create connection: Source → Destination
4. Click "Set up connection"
5. Save configuration
6. Click "Start sync"

### Step 6: Monitor Sync

1. Go to Airbyte UI
2. Click "Connections"
3. View connection status
4. Monitor sync progress
5. Check logs: `docker compose logs -f airbyte`

### Step 7: Verify Data

```sql
-- Check ingested data
SELECT 
    COUNT(*) as total_facts,
    COUNT(DISTINCT drug_name) as unique_drugs,
    MIN(ingested_at) as last_ingestion
FROM facts
WHERE ingestion_source = 'airbyte';

-- Check by drug
SELECT 
    drug_name,
    COUNT(*) as fact_count
    MIN(ingested_at) as first_ingested
FROM facts
WHERE ingestion_source = 'airbyte'
GROUP BY drug_name;
```

---

## Which Approach Should You Choose?

| Factor | Scheduler (Approach 2) | Airbyte (Approach 1) |
|---------|----------------------|---------------------|----------------|
| **Time to Start** | 1 hour | 2-3 days |
| **Complexity** | Low | High |
| **Cost** | Free | $50-100/month |
| **Maintenance** | Low | Medium |
| **Scalability** | Good | Excellent |
| **Flexibility** | Low (FDA only) | High (600+ connectors) |

**Recommendation**:
- **MVP**: Use Scheduler (Approach 2) - fastest path to automation
- **Production**: Use Airbyte (Approach 1) - when you need more data sources

---

## Troubleshooting

### Scheduler Issues

**Problem**: Script doesn't run
```bash
# Check cron is installed
which cron

# Check your crontab
crontab -l

# Check if cron service is running (Linux)
sudo systemctl status cron
# (mac)
sudo launchctl list | grep cron

# Test manually
python scripts/scheduler.py --mode daily
```

**Problem**: openFDA API errors
```bash
# Check logs
tail -f logs/ingestion.log

# Look for rate limit errors (429 status)
# If seeing many, increase delay in script
```

**Problem**: Database connection failed
```bash
# Check PostgreSQL is running
docker compose ps postgres

# Check logs
docker compose logs postgres | tail -50

# Test connection
docker exec -it truthlayer_postgres psql -U truthlayer -c "SELECT 1;"
```

### Airbyte Issues

**Problem**: Airbyte UI not accessible
```bash
# Check container is running
docker compose ps airbyte

# Check logs
docker compose logs airbyte

# Restart Airbyte
docker compose restart airbyte
```

**Problem**: Sync fails
```bash
# Check connection in Airbyte UI
# Verify PostgreSQL credentials
# Check openFDA API rate limits
# Check Airbyte logs for errors
```

---

## Next Steps

After Scheduler (Approach 2):
1. ✅ Document runbook
2. ✅ Set up alerting (email on failures)
3. ✅ Add Grafana dashboards for ingestion metrics
4. ✅ Monitor first week of runs
5. ⚠️  Consider migrating to Airbyte if you need more data sources

After Airbyte (Approach 1):
1. ✅ Set up monitoring for Airbyte
2. ✅ Configure webhooks for ingestion completions
3. ✅ Add more data sources (PubMed, DrugBank, ClinicalTrials.gov)
4. ✅ Set up data quality checks (Great Expectations)
5. ✅ Implement incremental syncs for efficiency

---

*Last Updated: January 20, 2024*
