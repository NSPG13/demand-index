from __future__ import annotations

import json

from demand_index.connectors.base import NormalizedJobPosting
from demand_index.db import get_connection
from demand_index.extraction import extract_tasks, slugify


def upsert_posting(posting: NormalizedJobPosting) -> str | None:
    with get_connection() as conn:
        row = conn.execute(
            """
            INSERT INTO job_postings (
              source, external_id, content_hash, title, description, company_name,
              location, country_code, remote_type, employment_type,
              salary_min, salary_max, salary_currency, salary_period, posted_at, raw_payload
            ) VALUES (
              %(source)s, %(external_id)s, %(content_hash)s, %(title)s, %(description)s,
              %(company_name)s, %(location)s, %(country_code)s, %(remote_type)s,
              %(employment_type)s, %(salary_min)s, %(salary_max)s, %(salary_currency)s,
              %(salary_period)s, %(posted_at)s, %(raw_payload)s::jsonb
            )
            ON CONFLICT (source, external_id) DO UPDATE SET
              content_hash = EXCLUDED.content_hash,
              title = EXCLUDED.title,
              description = EXCLUDED.description,
              salary_min = EXCLUDED.salary_min,
              salary_max = EXCLUDED.salary_max,
              posted_at = EXCLUDED.posted_at,
              ingested_at = NOW()
            RETURNING id
            """,
            {
                "source": posting.source,
                "external_id": posting.external_id,
                "content_hash": posting.content_hash,
                "title": posting.title,
                "description": posting.description,
                "company_name": posting.company_name,
                "location": posting.location,
                "country_code": posting.country_code,
                "remote_type": posting.remote_type,
                "employment_type": posting.employment_type,
                "salary_min": posting.salary_min,
                "salary_max": posting.salary_max,
                "salary_currency": posting.salary_currency,
                "salary_period": posting.salary_period,
                "posted_at": posting.posted_at,
                "raw_payload": json.dumps(posting.raw_payload) if posting.raw_payload else None,
            },
        ).fetchone()
        conn.commit()
        return str(row["id"]) if row else None


def ensure_task(slug: str, name: str) -> str:
    with get_connection() as conn:
        row = conn.execute(
            """
            INSERT INTO tasks (slug, name)
            VALUES (%s, %s)
            ON CONFLICT (slug) DO UPDATE SET updated_at = NOW()
            RETURNING id
            """,
            (slug, name),
        ).fetchone()
        conn.commit()
        return str(row["id"])


def link_posting_task(posting_id: str, task_id: str, relevance_score: float, method: str) -> None:
    with get_connection() as conn:
        conn.execute(
            """
            INSERT INTO posting_task_links (posting_id, task_id, relevance_score, extraction_method)
            VALUES (%s::uuid, %s::uuid, %s, %s)
            ON CONFLICT (posting_id, task_id) DO UPDATE SET relevance_score = EXCLUDED.relevance_score
            """,
            (posting_id, task_id, relevance_score, method),
        )
        if relevance_score < 0.75:
            conn.execute(
                """
                INSERT INTO review_queue (posting_id, proposed_task_slug, confidence, payload)
                SELECT %s::uuid, t.slug, %s, jsonb_build_object('task_id', t.id)
                FROM tasks t WHERE t.id = %s::uuid
                """,
                (posting_id, relevance_score, task_id),
            )
        conn.commit()


async def process_posting(posting: NormalizedJobPosting) -> bool:
    posting_id = upsert_posting(posting)
    if not posting_id:
        return False

    extraction = await extract_tasks(posting.content_hash, posting.title, posting.description)
    method = "llm" if extraction.tasks else "heuristic"
    for task in extraction.tasks:
        task_id = ensure_task(task.slug, task.name)
        link_posting_task(posting_id, task_id, task.relevance_score, method)

    if extraction.role_title:
        role_slug = slugify(extraction.role_title)
        with get_connection() as conn:
            conn.execute(
                """
                INSERT INTO job_roles (slug, name)
                VALUES (%s, %s)
                ON CONFLICT (slug) DO UPDATE SET updated_at = NOW()
                """,
                (role_slug, extraction.role_title),
            )
            conn.commit()

    return True
