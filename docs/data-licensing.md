# Data Licensing and Source Policy

## Phase 1 — Approved sources

| Source | Access method | Terms |
|--------|---------------|-------|
| [Adzuna API](https://developer.adzuna.com/terms) | Official REST API with app credentials | Free tier: ~5k requests/month; attribution required |
| Remotive / Arbeitnow | Public JSON feeds (planned) | Respect rate limits and attribution |
| USAJobs | Official government API (planned) | Public domain US government data |

## Phase 2 — Gated sources

### LinkedIn

**Do not scrape LinkedIn in MVP.**

Before enabling any LinkedIn integration:

1. Legal review of [LinkedIn User Agreement](https://www.linkedin.com/legal/user-agreement) and API terms
2. Prefer [LinkedIn Talent Solutions APIs](https://learn.microsoft.com/en-us/linkedin/talent/) or licensed data resellers
3. Document data retention and field-level restrictions
4. Implement connector behind feature flag (`LINKEDIN_ENABLED=false` by default)

The stub connector lives at `apps/worker/src/demand_index/connectors/linkedin.py`.

### Indeed

Before enabling Indeed:

1. Apply for [Indeed Publisher / OAuth APIs](https://docs.indeed.com/)
2. If denied, use licensed aggregators (Lightcast, Revelio, etc.)
3. Never scrape Indeed HTML at scale without explicit legal approval

Stub: `apps/worker/src/demand_index/connectors/indeed.py`.

## Data we store

- Job title, description, company, location, salary range (when provided)
- Normalized task extractions and market cap aggregates
- We do **not** store applicant PII or authenticated LinkedIn profile data

## Open source attribution

The dashboard includes a **Data Sources** page listing all active providers and last ingestion timestamp.
