-- Demand Index schema v1
-- Requires: CREATE EXTENSION IF NOT EXISTS vector; (pgvector on Neon)

CREATE EXTENSION IF NOT EXISTS "pgcrypto";
CREATE EXTENSION IF NOT EXISTS "vector";

CREATE TYPE entity_type AS ENUM ('task', 'workflow', 'role', 'problem');
CREATE TYPE review_status AS ENUM ('pending', 'approved', 'rejected');

-- Job postings from any connector
CREATE TABLE job_postings (
  id UUID PRIMARY KEY DEFAULT gen_random_uuid(),
  source TEXT NOT NULL,
  external_id TEXT NOT NULL,
  content_hash TEXT NOT NULL,
  title TEXT NOT NULL,
  description TEXT,
  company_name TEXT,
  location TEXT,
  country_code TEXT,
  remote_type TEXT,
  employment_type TEXT,
  salary_min NUMERIC,
  salary_max NUMERIC,
  salary_currency TEXT DEFAULT 'USD',
  salary_period TEXT DEFAULT 'annual',
  posted_at TIMESTAMPTZ,
  ingested_at TIMESTAMPTZ NOT NULL DEFAULT NOW(),
  raw_payload JSONB,
  UNIQUE (source, external_id)
);

CREATE INDEX idx_job_postings_source ON job_postings (source);
CREATE INDEX idx_job_postings_posted_at ON job_postings (posted_at DESC);
CREATE INDEX idx_job_postings_content_hash ON job_postings (content_hash);

-- Taxonomy entities
CREATE TABLE tasks (
  id UUID PRIMARY KEY DEFAULT gen_random_uuid(),
  slug TEXT NOT NULL UNIQUE,
  name TEXT NOT NULL,
  description TEXT,
  aliases TEXT[] DEFAULT '{}',
  embedding vector(1536),
  created_at TIMESTAMPTZ NOT NULL DEFAULT NOW(),
  updated_at TIMESTAMPTZ NOT NULL DEFAULT NOW()
);

CREATE TABLE workflows (
  id UUID PRIMARY KEY DEFAULT gen_random_uuid(),
  slug TEXT NOT NULL UNIQUE,
  name TEXT NOT NULL,
  description TEXT,
  aliases TEXT[] DEFAULT '{}',
  created_at TIMESTAMPTZ NOT NULL DEFAULT NOW(),
  updated_at TIMESTAMPTZ NOT NULL DEFAULT NOW()
);

CREATE TABLE job_roles (
  id UUID PRIMARY KEY DEFAULT gen_random_uuid(),
  slug TEXT NOT NULL UNIQUE,
  name TEXT NOT NULL,
  description TEXT,
  aliases TEXT[] DEFAULT '{}',
  created_at TIMESTAMPTZ NOT NULL DEFAULT NOW(),
  updated_at TIMESTAMPTZ NOT NULL DEFAULT NOW()
);

CREATE TABLE problems (
  id UUID PRIMARY KEY DEFAULT gen_random_uuid(),
  slug TEXT NOT NULL UNIQUE,
  name TEXT NOT NULL,
  description TEXT,
  category TEXT,
  aliases TEXT[] DEFAULT '{}',
  -- Phase 3 marketplace hooks
  funding_escrow_id TEXT,
  bounty_usd NUMERIC DEFAULT 0,
  created_at TIMESTAMPTZ NOT NULL DEFAULT NOW(),
  updated_at TIMESTAMPTZ NOT NULL DEFAULT NOW()
);

-- Relationships
CREATE TABLE workflow_tasks (
  workflow_id UUID NOT NULL REFERENCES workflows(id) ON DELETE CASCADE,
  task_id UUID NOT NULL REFERENCES tasks(id) ON DELETE CASCADE,
  sort_order INT DEFAULT 0,
  PRIMARY KEY (workflow_id, task_id)
);

CREATE TABLE role_workflows (
  role_id UUID NOT NULL REFERENCES job_roles(id) ON DELETE CASCADE,
  workflow_id UUID NOT NULL REFERENCES workflows(id) ON DELETE CASCADE,
  PRIMARY KEY (role_id, workflow_id)
);

CREATE TABLE problem_role_links (
  problem_id UUID NOT NULL REFERENCES problems(id) ON DELETE CASCADE,
  role_id UUID NOT NULL REFERENCES job_roles(id) ON DELETE CASCADE,
  confidence NUMERIC DEFAULT 1.0,
  PRIMARY KEY (problem_id, role_id)
);

CREATE TABLE posting_task_links (
  posting_id UUID NOT NULL REFERENCES job_postings(id) ON DELETE CASCADE,
  task_id UUID NOT NULL REFERENCES tasks(id) ON DELETE CASCADE,
  relevance_score NUMERIC NOT NULL DEFAULT 1.0,
  extraction_method TEXT NOT NULL DEFAULT 'llm',
  review_status review_status NOT NULL DEFAULT 'approved',
  created_at TIMESTAMPTZ NOT NULL DEFAULT NOW(),
  PRIMARY KEY (posting_id, task_id)
);

CREATE INDEX idx_posting_task_links_task ON posting_task_links (task_id);

-- Market cap snapshots (time series)
CREATE TABLE market_cap_snapshots (
  id UUID PRIMARY KEY DEFAULT gen_random_uuid(),
  entity_type entity_type NOT NULL,
  entity_id UUID NOT NULL,
  methodology_version TEXT NOT NULL DEFAULT 'v1',
  window_days INT NOT NULL DEFAULT 30,
  market_cap_usd NUMERIC NOT NULL DEFAULT 0,
  demand_score NUMERIC NOT NULL DEFAULT 0,
  velocity NUMERIC NOT NULL DEFAULT 0,
  composite_score NUMERIC NOT NULL DEFAULT 0,
  posting_count INT NOT NULL DEFAULT 0,
  unique_companies INT NOT NULL DEFAULT 0,
  sources TEXT[] DEFAULT '{}',
  median_salary_usd NUMERIC,
  average_salary_usd NUMERIC,
  computed_at TIMESTAMPTZ NOT NULL DEFAULT NOW()
);

CREATE INDEX idx_market_cap_entity ON market_cap_snapshots (entity_type, entity_id, computed_at DESC);
CREATE INDEX idx_market_cap_composite ON market_cap_snapshots (entity_type, composite_score DESC);

-- Extraction cache to control LLM costs
CREATE TABLE extraction_cache (
  content_hash TEXT PRIMARY KEY,
  result JSONB NOT NULL,
  model TEXT,
  created_at TIMESTAMPTZ NOT NULL DEFAULT NOW()
);

-- Low-confidence links for human review
CREATE TABLE review_queue (
  id UUID PRIMARY KEY DEFAULT gen_random_uuid(),
  posting_id UUID REFERENCES job_postings(id) ON DELETE CASCADE,
  proposed_task_slug TEXT NOT NULL,
  confidence NUMERIC NOT NULL,
  payload JSONB,
  status review_status NOT NULL DEFAULT 'pending',
  created_at TIMESTAMPTZ NOT NULL DEFAULT NOW()
);

-- Phase 3 participant hooks
CREATE TABLE participants (
  id UUID PRIMARY KEY DEFAULT gen_random_uuid(),
  display_name TEXT,
  wallet_address TEXT,
  stripe_connect_account_id TEXT,
  reputation_score NUMERIC DEFAULT 0,
  created_at TIMESTAMPTZ NOT NULL DEFAULT NOW()
);

-- Ingestion run log
CREATE TABLE ingestion_runs (
  id UUID PRIMARY KEY DEFAULT gen_random_uuid(),
  connector TEXT NOT NULL,
  started_at TIMESTAMPTZ NOT NULL DEFAULT NOW(),
  finished_at TIMESTAMPTZ,
  postings_fetched INT DEFAULT 0,
  postings_inserted INT DEFAULT 0,
  status TEXT NOT NULL DEFAULT 'running',
  error_message TEXT
);
