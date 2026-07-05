from __future__ import annotations

import json
import re
from dataclasses import dataclass

from demand_index.config import settings
from demand_index.db import get_connection


@dataclass
class ExtractedTask:
    name: str
    slug: str
    relevance_score: float


@dataclass
class ExtractionResult:
    tasks: list[ExtractedTask]
    seniority: str = "unknown"
    skills: list[str] | None = None
    role_title: str | None = None
    problem_tags: list[str] | None = None


def slugify(value: str) -> str:
    slug = re.sub(r"[^a-z0-9]+", "-", value.lower()).strip("-")
    return slug or "task"


def heuristic_extract(title: str, description: str | None) -> ExtractionResult:
    text = f"{title}. {description or ''}"
    candidates = [
        "write code",
        "review code",
        "deploy services",
        "manage stakeholders",
        "analyze data",
        "design systems",
        "conduct interviews",
        "write documentation",
        "automate workflows",
        "monitor infrastructure",
    ]
    tasks: list[ExtractedTask] = []
    lower = text.lower()
    for candidate in candidates:
        if any(token in lower for token in candidate.split()):
            tasks.append(
                ExtractedTask(name=candidate.title(), slug=slugify(candidate), relevance_score=0.7)
            )
    if not tasks:
        tasks.append(ExtractedTask(name=title[:80], slug=slugify(title), relevance_score=0.9))
    return ExtractionResult(tasks=tasks[:10], role_title=title, problem_tags=[])


async def extract_tasks(content_hash: str, title: str, description: str | None) -> ExtractionResult:
    with get_connection() as conn:
        row = conn.execute(
            "SELECT result FROM extraction_cache WHERE content_hash = %s",
            (content_hash,),
        ).fetchone()
        if row:
            payload = row["result"]
            return ExtractionResult(
                tasks=[
                    ExtractedTask(**task) for task in payload.get("tasks", [])
                ],
                seniority=payload.get("seniority", "unknown"),
                skills=payload.get("skills", []),
                role_title=payload.get("role_title"),
                problem_tags=payload.get("problem_tags", []),
            )

    if settings.openai_api_key:
        result = await _llm_extract(title, description)
    else:
        result = heuristic_extract(title, description)

    payload = {
        "tasks": [task.__dict__ for task in result.tasks],
        "seniority": result.seniority,
        "skills": result.skills or [],
        "role_title": result.role_title,
        "problem_tags": result.problem_tags or [],
    }
    with get_connection() as conn:
        conn.execute(
            """
            INSERT INTO extraction_cache (content_hash, result, model)
            VALUES (%s, %s::jsonb, %s)
            ON CONFLICT (content_hash) DO NOTHING
            """,
            (content_hash, json.dumps(payload), "openai" if settings.openai_api_key else "heuristic"),
        )
        conn.commit()
    return result


async def _llm_extract(title: str, description: str | None) -> ExtractionResult:
    from openai import OpenAI

    client = OpenAI(api_key=settings.openai_api_key)
    prompt = (
        "Extract 3-10 atomic work tasks from this job posting. "
        "Return JSON with keys: tasks (array of {name, slug, relevance_score}), "
        "seniority, skills, role_title, problem_tags."
    )
    response = client.chat.completions.create(
        model="gpt-4o-mini",
        response_format={"type": "json_object"},
        messages=[
            {"role": "system", "content": prompt},
            {"role": "user", "content": f"Title: {title}\n\nDescription: {description or ''}"},
        ],
    )
    content = response.choices[0].message.content or "{}"
    payload = json.loads(content)
    tasks = [
        ExtractedTask(
            name=task.get("name", "Task"),
            slug=task.get("slug") or slugify(task.get("name", "task")),
            relevance_score=float(task.get("relevance_score", 0.8)),
        )
        for task in payload.get("tasks", [])
    ]
    if not tasks:
        return heuristic_extract(title, description)
    return ExtractionResult(
        tasks=tasks,
        seniority=payload.get("seniority", "unknown"),
        skills=payload.get("skills", []),
        role_title=payload.get("role_title", title),
        problem_tags=payload.get("problem_tags", []),
    )
