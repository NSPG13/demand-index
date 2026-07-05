import asyncio

from demand_index.scoring import run_ingestion


async def main() -> None:
    result = await run_ingestion(max_pages=5)
    print(result)


asyncio.run(main())
