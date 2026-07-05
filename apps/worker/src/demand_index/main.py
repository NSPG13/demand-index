from __future__ import annotations

from contextlib import asynccontextmanager

from apscheduler.schedulers.asyncio import AsyncIOScheduler
from fastapi import FastAPI, HTTPException, Query

from demand_index.config import settings
from demand_index.db import get_connection
from demand_index.scoring import METHODOLOGY_VERSION, WINDOW_DAYS, run_ingestion

scheduler = AsyncIOScheduler()


def _serialize_ingestion_run(row: object) -> dict:
    started_at = row["started_at"]
    finished_at = row["finished_at"]
    return {
        "id": str(row["id"]),
        "connector": row["connector"],
        "startedAt": started_at.isoformat() if started_at else None,
        "finishedAt": finished_at.isoformat() if finished_at else None,
        "postingsFetched": int(row["postings_fetched"] or 0),
        "postingsInserted": int(row["postings_inserted"] or 0),
        "status": row["status"],
        "errorMessage": row["error_message"],
    }


@asynccontextmanager
async def lifespan(app: FastAPI):
    scheduler.add_job(
        run_ingestion,
        "interval",
        minutes=settings.ingestion_interval_minutes,
        id="ingestion",
        replace_existing=True,
    )
    scheduler.start()
    yield
    scheduler.shutdown()


app = FastAPI(title="Demand Index Worker", version="0.1.0", lifespan=lifespan)


@app.get("/health")
async def health() -> dict:
    return {"status": "ok"}


@app.post("/jobs/ingest")
async def trigger_ingestion(max_pages: int = Query(default=3, ge=1, le=20)) -> dict:
    return await run_ingestion(max_pages=max_pages)


@app.get("/v1/ingestion-runs")
async def list_ingestion_runs(limit: int = Query(default=5, ge=1, le=20)) -> dict:
    with get_connection() as conn:
        rows = conn.execute(
            """
            SELECT id, connector, started_at, finished_at, postings_fetched, postings_inserted, status, error_message
            FROM ingestion_runs
            ORDER BY started_at DESC
            LIMIT %s
            """,
            (limit,),
        ).fetchall()
    return {"runs": [_serialize_ingestion_run(row) for row in rows]}


def _latest_snapshots(entity_type: str, limit: int = 50) -> list[dict]:
    table_map = {
        "task": "tasks",
        "workflow": "workflows",
        "role": "job_roles",
        "problem": "problems",
    }
    table = table_map.get(entity_type)
    if not table:
        raise HTTPException(status_code=400, detail="Invalid entity type")

    with get_connection() as conn:
        rows = conn.execute(
            f"""
            SELECT DISTINCT ON (e.id)
              e.slug,
              e.name,
              s.market_cap_usd,
              s.composite_score,
              s.demand_score,
              s.velocity,
              s.posting_count,
              s.sources,
              s.window_days,
              s.methodology_version,
              s.median_salary_usd,
              s.average_salary_usd,
              s.computed_at
            FROM {table} e
            JOIN market_cap_snapshots s
              ON s.entity_id = e.id AND s.entity_type = %s
            ORDER BY e.id, s.computed_at DESC
            LIMIT %s
            """,
            (entity_type, limit),
        ).fetchall()
    return [dict(row) for row in rows]


@app.get("/v1/{entity_type}s")
async def list_entities(entity_type: str, limit: int = Query(default=50, ge=1, le=200)) -> dict:
    if entity_type not in {"task", "workflow", "role", "problem"}:
        raise HTTPException(status_code=404, detail="Unknown entity type")
    items = _latest_snapshots(entity_type, limit)
    items.sort(key=lambda item: item["composite_score"], reverse=True)
    return {"entityType": entity_type, "items": items}


@app.get("/v1/{entity_type}s/{slug}/marketcap")
async def get_market_cap(entity_type: str, slug: str) -> dict:
    table_map = {
        "task": "tasks",
        "workflow": "workflows",
        "role": "job_roles",
        "problem": "problems",
    }
    if entity_type not in table_map:
        raise HTTPException(status_code=404, detail="Unknown entity type")

    with get_connection() as conn:
        row = conn.execute(
            f"""
            SELECT e.slug, e.name, s.*
            FROM {table_map[entity_type]} e
            JOIN market_cap_snapshots s
              ON s.entity_id = e.id AND s.entity_type = %s
            WHERE e.slug = %s
            ORDER BY s.computed_at DESC
            LIMIT 1
            """,
            (entity_type, slug),
        ).fetchone()

    if not row:
        raise HTTPException(status_code=404, detail="Entity not found")

    return {
        "entityType": entity_type,
        "slug": row["slug"],
        "name": row["name"],
        "marketCapUsd": float(row["market_cap_usd"]),
        "compositeScore": float(row["composite_score"]),
        "demandScore": float(row["demand_score"]),
        "velocity": float(row["velocity"]),
        "postingCount30d": int(row["posting_count"]),
        "methodologyVersion": row["methodology_version"],
        "sources": row["sources"] or [],
        "medianSalaryUsd": float(row["median_salary_usd"]) if row["median_salary_usd"] else None,
        "averageSalaryUsd": float(row["average_salary_usd"]) if row["average_salary_usd"] else None,
        "updatedAt": row["computed_at"].isoformat(),
    }


@app.get("/v1/search")
async def search(q: str = Query(min_length=2), limit: int = Query(default=20, ge=1, le=100)) -> dict:
    pattern = f"%{q}%"
    results: list[dict] = []
    with get_connection() as conn:
        for entity_type, table in [
            ("task", "tasks"),
            ("workflow", "workflows"),
            ("role", "job_roles"),
            ("problem", "problems"),
        ]:
            rows = conn.execute(
                f"""
                SELECT e.slug, e.name, s.composite_score, s.market_cap_usd
                FROM {table} e
                LEFT JOIN LATERAL (
                  SELECT composite_score, market_cap_usd
                  FROM market_cap_snapshots
                  WHERE entity_id = e.id AND entity_type = %s
                  ORDER BY computed_at DESC
                  LIMIT 1
                ) s ON TRUE
                WHERE e.name ILIKE %s OR e.slug ILIKE %s
                LIMIT %s
                """,
                (entity_type, pattern, pattern, limit),
            ).fetchall()
            for row in rows:
                results.append(
                    {
                        "entityType": entity_type,
                        "slug": row["slug"],
                        "name": row["name"],
                        "compositeScore": float(row["composite_score"] or 0),
                        "marketCapUsd": float(row["market_cap_usd"] or 0),
                    }
                )
    results.sort(key=lambda item: item["compositeScore"], reverse=True)
    return {"query": q, "results": results[:limit]}


@app.get("/v1/methodology")
async def methodology() -> dict:
    return {
        "version": METHODOLOGY_VERSION,
        "description": "Market cap estimates aggregate imputed annual compensation from linked job postings.",
        "formula": {
            "postingValue": "annual_salary_mid ?? imputed_salary(task, geo, seniority)",
            "taskMarketCap": "SUM(posting_value * task_relevance_score * posting_weight)",
            "compositeScore": "normalize(market_cap)*0.5 + normalize(demand_score)*0.3 + normalize(velocity)*0.2",
            "rollUp": "workflow = sum(tasks); role = sum(workflows); problem = sum(roles/workflows) + bounties",
        },
        "windowDays": WINDOW_DAYS,
    }
