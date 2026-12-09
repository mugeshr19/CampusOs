import asyncio

import asyncpg

from app.core.config import settings


async def main() -> None:
    conn = await asyncpg.connect(settings.database_url)
    version = await conn.fetchval("SELECT version()")
    await conn.close()
    print("Connected:", version.split(",")[0])


asyncio.run(main())