"""Phase 2 connector stub — requires legal review before implementation."""

from __future__ import annotations

from demand_index.connectors.base import NormalizedJobPosting


class LinkedInConnector:
    name = "linkedin"

    async def fetch_postings(self, *, page: int = 1, max_pages: int = 5) -> list[NormalizedJobPosting]:
        raise NotImplementedError(
            "LinkedIn ingestion is phase-gated. See docs/data-licensing.md before enabling."
        )
