from __future__ import annotations

from datetime import datetime, timezone

from demand_index.connectors.adzuna import AdzunaConnector
from demand_index.db import get_connection
from demand_index.ingestion import process_posting


METHODOLOGY_VERSION = "v1"
WINDOW_DAYS = 30


def _posting_value(salary_min: float | None, salary_max: float | None) -> float:
    if salary_min and salary_max:
        return (salary_min + salary_max) / 2
    if salary_max:
        return salary_max
    if salary_min:
        return salary_min
    return 75000.0


def _freshness_weight(posted_at: datetime | None) -> float:
    if not posted_at:
        return 0.5
    days_old = (datetime.now(timezone.utc) - posted_at).days
    return max(0.1, 1.0 - (days_old / 90.0))


def _compute_composite_score(market_cap_usd: float, demand_score: float, velocity: float, max_cap: float) -> float:
    if max_cap <= 0:
        return 0.0
    normalized_market_cap = market_cap_usd / max_cap
    normalized_demand = min(demand_score / 100.0, 1.0)
    normalized_velocity = min(velocity / 100.0, 1.0)
    return normalized_market_cap * 0.5 + normalized_demand * 0.3 + normalized_velocity * 0.2


def _calculate_median(values: list[float]) -> float | None:
    if not values:
        return None
    sorted_values = sorted(values)
    n = len(sorted_values)
    if n % 2 == 0:
        return (sorted_values[n // 2 - 1] + sorted_values[n // 2]) / 2
    else:
        return sorted_values[n // 2]


def _calculate_average(values: list[float]) -> float | None:
    if not values:
        return None
    return sum(values) / len(values)


def _upsert_snapshot(
    conn,
    entity_type: str,
    entity_id: str,
    market_cap_usd: float,
    demand_score: float,
    velocity: float,
    posting_count: int,
    unique_companies: int,
    sources: list[str],
    max_cap: float,
    median_salary: float | None = None,
    average_salary: float | None = None,
) -> None:
    composite = _compute_composite_score(market_cap_usd, demand_score, velocity, max_cap)
    conn.execute(
        """
        INSERT INTO market_cap_snapshots (
          entity_type, entity_id, methodology_version, window_days,
          market_cap_usd, demand_score, velocity, composite_score,
          posting_count, unique_companies, sources,
          median_salary_usd, average_salary_usd
        ) VALUES (
          %s, %s::uuid, %s, %s, %s, %s, %s, %s, %s, %s, %s, %s, %s
        )
        """,
        (
            entity_type,
            entity_id,
            METHODOLOGY_VERSION,
            WINDOW_DAYS,
            market_cap_usd,
            demand_score,
            velocity,
            composite,
            posting_count,
            unique_companies,
            sources,
            median_salary,
            average_salary,
        ),
    )


def compute_task_scores() -> int:
    with get_connection() as conn:
        rows = conn.execute(
            """
            SELECT
              t.id AS task_id,
              jp.id AS posting_id,
              jp.source,
              jp.company_name,
              jp.salary_min,
              jp.salary_max,
              jp.posted_at,
              ptl.relevance_score
            FROM posting_task_links ptl
            JOIN tasks t ON t.id = ptl.task_id
            JOIN job_postings jp ON jp.id = ptl.posting_id
            WHERE jp.posted_at >= NOW() - INTERVAL '30 days'
            """,
        ).fetchall()

        aggregates: dict[str, dict] = {}
        for row in rows:
            task_id = str(row["task_id"])
            if task_id not in aggregates:
                aggregates[task_id] = {
                    "market_cap_usd": 0.0,
                    "posting_ids": set(),
                    "companies": set(),
                    "sources": set(),
                    "salaries": [],
                }
            agg = aggregates[task_id]
            salary_value = _posting_value(float(row["salary_min"]) if row["salary_min"] is not None else None, float(row["salary_max"]) if row["salary_max"] is not None else None)
            posting_value = float(salary_value)
            weight = _freshness_weight(row["posted_at"]) * float(row["relevance_score"])
            agg["market_cap_usd"] += posting_value * weight
            agg["posting_ids"].add(str(row["posting_id"]))
            agg["salaries"].append(salary_value)
            if row["company_name"]:
                agg["companies"].add(row["company_name"])
            agg["sources"].add(row["source"])

        if not aggregates:
            return 0

        caps = [item["market_cap_usd"] for item in aggregates.values()]
        max_task_cap = max(caps) or 1.0

        count = 0
        for task_id, agg in aggregates.items():
            demand_score = len(agg["posting_ids"]) * (1 + len(agg["companies"]) ** 0.5)
            velocity = 0.0
            median_salary = _calculate_median(agg["salaries"])
            average_salary = _calculate_average(agg["salaries"])
            _upsert_snapshot(
                conn,
                "task",
                task_id,
                agg["market_cap_usd"],
                demand_score,
                velocity,
                len(agg["posting_ids"]),
                len(agg["companies"]),
                list(agg["sources"]),
                max_task_cap,
                median_salary,
                average_salary,
            )
            count += 1

        workflow_rows = conn.execute(
            """
            SELECT DISTINCT ON (wt.workflow_id, wt.task_id)
              wt.workflow_id AS workflow_id,
              wt.task_id,
              s.market_cap_usd,
              s.composite_score,
              s.sources
            FROM workflow_tasks wt
            JOIN (
              SELECT DISTINCT ON (entity_id)
                entity_id,
                market_cap_usd,
                composite_score,
                sources
              FROM market_cap_snapshots
              WHERE entity_type = 'task'
              ORDER BY entity_id, computed_at DESC
            ) s ON s.entity_id = wt.task_id
            ORDER BY wt.workflow_id, wt.task_id
            """,
        ).fetchall()

        workflow_aggregates: dict[str, dict] = {}
        for row in workflow_rows:
            workflow_id = str(row["workflow_id"])
            if workflow_id not in workflow_aggregates:
                workflow_aggregates[workflow_id] = {
                    "market_cap_usd": 0.0,
                    "demand_score": 0.0,
                    "velocity": 0.0,
                    "posting_count": 0,
                    "companies": set(),
                    "sources": set(),
                }
            agg = workflow_aggregates[workflow_id]
            agg["market_cap_usd"] += float(row["market_cap_usd"] or 0.0)
            agg["demand_score"] += float(row["composite_score"] or 0.0)
            agg["posting_count"] += 1
            for source in row["sources"] or []:
                agg["sources"].add(source)

        workflow_caps = [agg["market_cap_usd"] for agg in workflow_aggregates.values()]
        max_workflow_cap = max(workflow_caps) if workflow_caps else 1.0
        for workflow_id, agg in workflow_aggregates.items():
            _upsert_snapshot(
                conn,
                "workflow",
                workflow_id,
                agg["market_cap_usd"],
                agg["demand_score"],
                agg["velocity"],
                agg["posting_count"],
                len(agg["companies"]),
                list(agg["sources"]),
                max_workflow_cap,
                None,
                None,
            )

        role_rows = conn.execute(
            """
            SELECT DISTINCT ON (rw.role_id, rw.workflow_id)
              rw.role_id AS role_id,
              rw.workflow_id,
              s.market_cap_usd,
              s.composite_score,
              s.sources
            FROM role_workflows rw
            JOIN (
              SELECT DISTINCT ON (entity_id)
                entity_id,
                market_cap_usd,
                composite_score,
                sources
              FROM market_cap_snapshots
              WHERE entity_type = 'workflow'
              ORDER BY entity_id, computed_at DESC
            ) s ON s.entity_id = rw.workflow_id
            ORDER BY rw.role_id, rw.workflow_id
            """,
        ).fetchall()

        role_aggregates: dict[str, dict] = {}
        for row in role_rows:
            role_id = str(row["role_id"])
            if role_id not in role_aggregates:
                role_aggregates[role_id] = {
                    "market_cap_usd": 0.0,
                    "demand_score": 0.0,
                    "velocity": 0.0,
                    "posting_count": 0,
                    "companies": set(),
                    "sources": set(),
                }
            agg = role_aggregates[role_id]
            agg["market_cap_usd"] += float(row["market_cap_usd"] or 0.0)
            agg["demand_score"] += float(row["composite_score"] or 0.0)
            agg["posting_count"] += 1
            for source in row["sources"] or []:
                agg["sources"].add(source)

        role_caps = [agg["market_cap_usd"] for agg in role_aggregates.values()]
        max_role_cap = max(role_caps) if role_caps else 1.0
        for role_id, agg in role_aggregates.items():
            _upsert_snapshot(
                conn,
                "role",
                role_id,
                agg["market_cap_usd"],
                agg["demand_score"],
                agg["velocity"],
                agg["posting_count"],
                len(agg["companies"]),
                list(agg["sources"]),
                max_role_cap,
                None,
                None,
            )

        conn.commit()
        return count


async def run_ingestion(max_pages: int = 3) -> dict:
    connector = AdzunaConnector()
    run_id = None
    inserted = 0

    with get_connection() as conn:
        row = conn.execute(
            """
            INSERT INTO ingestion_runs (connector, status)
            VALUES (%s, 'running')
            RETURNING id
            """,
            (connector.name,),
        ).fetchone()
        run_id = str(row["id"])
        conn.commit()

    try:
        postings = await connector.fetch_postings(max_pages=max_pages)
        for posting in postings:
            if await process_posting(posting):
                inserted += 1
        scored = compute_task_scores()
        with get_connection() as conn:
            conn.execute(
                """
                UPDATE ingestion_runs
                SET finished_at = NOW(), postings_fetched = %s, postings_inserted = %s, status = 'completed'
                WHERE id = %s::uuid
                """,
                (len(postings), inserted, run_id),
            )
            conn.commit()
        return {"fetched": len(postings), "processed": inserted, "scored": scored}
    except Exception as exc:
        with get_connection() as conn:
            conn.execute(
                """
                UPDATE ingestion_runs
                SET finished_at = NOW(), status = 'failed', error_message = %s
                WHERE id = %s::uuid
                """,
                (str(exc), run_id),
            )
            conn.commit()
        raise
