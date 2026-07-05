from __future__ import annotations

from dataclasses import dataclass
from datetime import datetime
from typing import Any, Protocol


@dataclass
class NormalizedJobPosting:
    source: str
    external_id: str
    content_hash: str
    title: str
    description: str | None = None
    company_name: str | None = None
    location: str | None = None
    country_code: str | None = None
    remote_type: str = "unknown"
    employment_type: str = "unknown"
    salary_min: float | None = None
    salary_max: float | None = None
    salary_currency: str = "USD"
    salary_period: str = "annual"
    posted_at: datetime | None = None
    raw_payload: dict[str, Any] | None = None


class JobConnector(Protocol):
    name: str

    async def fetch_postings(self, *, page: int = 1, max_pages: int = 5) -> list[NormalizedJobPosting]:
        ...
