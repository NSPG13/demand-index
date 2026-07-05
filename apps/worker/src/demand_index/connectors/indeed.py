"""Phase 2 connector stub — requires Indeed Publisher API approval."""

from __future__ import annotations

from demand_index.connectors.base import NormalizedJobPosting


class IndeedConnector:
    name = "indeed"

    async def fetch_postings(self, *, page: int = 1, max_pages: int = 5) -> list[NormalizedJobPosting]:
        raise NotImplementedError(
            "Indeed ingestion is phase-gated. Apply for Indeed Publisher API or use a licensed aggregator."
        )
