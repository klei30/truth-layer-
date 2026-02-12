-- Migration: Add Ingestion Tracking to Facts Table
-- This adds tracking columns for automated data ingestion

-- Author: TruthLayer
-- Date: 2024-01-20
-- Description: Track data sources, ingestion timestamps, and dataset versions

-- Add ingestion metadata tracking
ALTER TABLE facts ADD COLUMN IF NOT EXISTS ingestion_source TEXT DEFAULT 'manual';

-- Track when data was ingested
ALTER TABLE facts ADD COLUMN IF NOT EXISTS ingested_at TIMESTAMP DEFAULT NOW();

-- Track dataset version for reproducibility
ALTER TABLE facts ADD COLUMN IF NOT EXISTS dataset_version TEXT;

-- Create indexes for performance and tracking
CREATE INDEX IF NOT EXISTS facts_ingested_at_idx ON facts(ingested_at DESC);
CREATE INDEX IF NOT EXISTS facts_source_idx ON facts(ingestion_source);
CREATE INDEX IF NOT EXISTS facts_dataset_version_idx ON facts(dataset_version);

-- Backfill existing records
UPDATE facts
SET ingestion_source = 'initial_import'
WHERE ingestion_source IS NULL;

-- Grant permissions to application user
GRANT ALL PRIVILEGES ON ALL TABLES TO truthlayer WITH GRANT OPTION;

-- Comments for documentation:
-- 1. ingestion_source: Tracks where data came from (manual, airbyte, scheduler)
-- 2. ingested_at: Timestamp when data was loaded
-- 3. dataset_version: Version identifier for the facts
-- 4. Source: openFDA/drug/label is implied, but tracked in table
-- 5. drug_name, category: Already existing columns

-- Expected queries for monitoring:
-- SELECT ingestion_source, COUNT(*) FROM facts GROUP BY ingestion_source;
-- SELECT MAX(ingested_at) FROM facts WHERE ingestion_source = 'airbyte';
-- SELECT COUNT(*) FROM facts WHERE ingested_at > NOW() - INTERVAL '7 days' AND ingestion_source = 'airbyte';
