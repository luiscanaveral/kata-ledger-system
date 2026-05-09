from __future__ import annotations

import asyncio
import random
from uuid import uuid4

import asyncpg

from src.settings import settings

CURRENCIES = ["USD", "EUR", "GBP", "CAD", "AUD", "JPY", "CHF", "MXN", "BRL", "INR"]


async def main() -> None:
    pool = await asyncpg.create_pool(settings.database_url)
    async with pool.acquire() as conn:
        ids = [str(uuid4()) for _ in range(1000)]
        values = ",".join(f"('{id}', '{random.choice(CURRENCIES)}')" for id in ids)
        await conn.execute(f"INSERT INTO accounts (id, currency) VALUES {values}")
    print(f"Created {len(ids)} accounts")
    await pool.close()


if __name__ == "__main__":
    asyncio.run(main())
