-- Add dosage calculation columns to facts table

ALTER TABLE facts ADD COLUMN IF NOT EXISTS tablet_strength_mg NUMERIC;
ALTER TABLE facts ADD COLUMN IF NOT EXISTS tablet_count INTEGER;
ALTER TABLE facts ADD COLUMN IF NOT EXISTS max_daily_mg NUMERIC;
ALTER TABLE facts ADD COLUMN IF NOT EXISTS dose_context TEXT DEFAULT 'prescription';
ALTER TABLE facts ADD COLUMN IF NOT EXISTS calculation_source TEXT;

-- Add indexes for performance
CREATE INDEX IF NOT EXISTS facts_tablet_strength_idx ON facts(tablet_strength_mg) WHERE tablet_strength_mg IS NOT NULL;
CREATE INDEX IF NOT EXISTS facts_max_daily_mg_idx ON facts(max_daily_mg) WHERE max_daily_mg IS NOT NULL;
CREATE INDEX IF NOT EXISTS facts_dose_context_idx ON facts(dose_context);

-- Add comments
COMMENT ON COLUMN facts.tablet_strength_mg IS 'Tablet strength in milligrams';
COMMENT ON COLUMN facts.tablet_count IS 'Maximum number of tablets per time period';
COMMENT ON COLUMN facts.max_daily_mg IS 'Maximum daily dose in milligrams (calculated or explicit)';
COMMENT ON COLUMN facts.dose_context IS 'Dosage context: otc, prescription, pediatric, elderly';
COMMENT ON COLUMN facts.calculation_source IS 'How max_daily_mg was determined: calculated, explicit, or NULL';
