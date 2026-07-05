import asyncio

import httpx


async def main() -> None:
    async with httpx.AsyncClient(timeout=30.0) as client:
        response = await client.get(
            "https://api.adzuna.com/v1/api/jobs/us/search/1",
            params={
                "app_id": "1afc78b9",
                "app_key": "5aaff7f30ffe02c2eec824bc6e50b628",
                "results_per_page": 2,
                "sort_by": "date",
            },
        )
        print("status", response.status_code)
        data = response.json()
        print("count", data.get("count"))
        results = data.get("results") or []
        if results:
            print("first", results[0].get("title"))


asyncio.run(main())
