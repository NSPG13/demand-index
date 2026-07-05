-- Migration to add salary statistics to market_cap_snapshots

ALTER TABLE market_cap_snapshots
ADD COLUMN
IF NOT EXISTS median_salary_usd NUMERIC,
ADD COLUMN
IF NOT EXISTS average_salary_usd NUMERIC;
