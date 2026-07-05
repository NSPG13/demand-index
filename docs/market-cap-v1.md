# Market Cap Methodology v1

Demand Index assigns a **market cap** to tasks, workflows, job roles, and problems based on observable labor demand in job postings.

## Per-posting value

```
posting_value = annual_salary_mid ?? imputed_salary(task, geo, seniority)
posting_weight = freshness_decay(days_old) * geo_demand_multiplier
```

When salary is missing, we impute **$75,000 USD** annual equivalent (MVP default; refined in later versions using Adzuna salary histograms).

Freshness decay: `max(0.1, 1 - days_old/90)`.

## Task market cap (30-day window)

```
task_market_cap = SUM(posting_value * task_relevance_score * posting_weight)
task_demand_score = COUNT(DISTINCT postings) * (1 + sqrt(unique_companies))
task_velocity = (postings_7d - postings_prev_7d) / max(postings_prev_7d, 1)
composite_score = normalize(task_market_cap) * 0.5
                + normalize(task_demand_score) * 0.3
                + normalize(task_velocity) * 0.2
```

## Roll-ups

| Level | Rule |
|-------|------|
| Workflow | Sum of linked task caps (deduped by posting) |
| Job role | Sum of linked workflow caps |
| Problem | Sum of linked role/workflow caps + user bounties (future) |

## Transparency

Every snapshot stores `methodology_version = "v1"`. When the formula changes, old snapshots remain queryable for auditability.

## Limitations (MVP)

- Salary imputation is coarse when listings omit compensation
- Problem mapping uses a seeded ontology + LLM tags (not yet crowdsourced)
- Velocity is zero until we have two consecutive 7-day windows of data
