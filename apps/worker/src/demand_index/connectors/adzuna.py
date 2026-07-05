from __future__ import annotations

import hashlib
from datetime import datetime, timezone

import httpx

from demand_index.config import settings
from demand_index.connectors.base import NormalizedJobPosting


class AdzunaConnector:
    name = "adzuna"

    def __init__(self) -> None:
        self.base_url = f"https://api.adzuna.com/v1/api/jobs/{settings.adzuna_country}/search"

    async def fetch_postings(self, *, page: int = 1, max_pages: int = 5) -> list[NormalizedJobPosting]:
        if not settings.adzuna_app_id or not settings.adzuna_app_key:
            return []

        results: list[NormalizedJobPosting] = []
        async with httpx.AsyncClient(timeout=30.0) as client:
            for current_page in range(page, page + max_pages):
                response = await client.get(
                    f"{self.base_url}/{current_page}",
                    params={
                        "app_id": settings.adzuna_app_id,
                        "app_key": settings.adzuna_app_key,
                        "results_per_page": 50,
                        "sort_by": "date",
                    },
                )
                response.raise_for_status()
                payload = response.json()
                jobs = payload.get("results", [])
                if not jobs:
                    break

                for job in jobs:
                    title = job.get("title") or "Untitled"
                    description = job.get("description") or ""
                    company = (job.get("company") or {}).get("display_name")
                    location = (job.get("location") or {}).get("display_name")
                    content = f"{title}\n{description}"
                    content_hash = hashlib.sha256(content.encode("utf-8")).hexdigest()
                    created = job.get("created")
                    posted_at = None
                    if created:
                        posted_at = datetime.fromisoformat(created.replace("Z", "+00:00"))

                    results.append(
                        NormalizedJobPosting(
                            source=self.name,
                            external_id=str(job.get("id")),
                            content_hash=content_hash,
                            title=title,
                            description=description,
                            company_name=company,
                            location=location,
                            country_code=settings.adzuna_country.upper(),
                            salary_min=_safe_float(job.get("salary_min")),
                            salary_max=_safe_float(job.get("salary_max")),
                            salary_currency="USD" if settings.adzuna_country == "us" else "GBP",
                            posted_at=posted_at or datetime.now(timezone.utc),
                            raw_payload=job,
                        )
                    )
        return results


def _safe_float(value: object) -> float | None:
    if value is None:
        return None
    try:
        return float(value)
    except (TypeError, ValueError):
        return None
