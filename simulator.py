from __future__ import annotations

import argparse
import asyncio
import random
import signal
import time
from uuid import uuid4

import asyncpg
import schedule
from loguru import logger

from db.models import EntryCreate, TransactionCreate
from posting import PostingEngine, PostingError
from settings import settings

AMOUNTS = ["10.00", "25.00", "50.00", "100.00", "250.00"]


async def post_random_transfer(pool: asyncpg.Pool) -> None:
    async with pool.acquire() as conn:
        rows = await conn.fetch("SELECT id FROM accounts ORDER BY RANDOM() LIMIT 2")
        if len(rows) < 2:
            logger.warning("Not enough accounts to transfer")
            return

        debitor, creditor = rows[0]["id"], rows[1]["id"]
        amount = random.choice(AMOUNTS)

        engine = PostingEngine(conn)
        payload = TransactionCreate(
            idempotency_key=str(uuid4()),
            reference=f"sim-{int(time.time())}",
            entries=[
                EntryCreate(account_id=debitor, amount=amount, direction="debit"),
                EntryCreate(account_id=creditor, amount=amount, direction="credit"),
            ],
        )

        try:
            result = await engine.post(payload)
            logger.success(
                "Transferred {} from {} to {} (txn={})",
                amount,
                debitor,
                creditor,
                result["id"],
            )
        except PostingError as e:
            logger.warning("Transfer failed: {}", e)


def run_loop(duration: int | None = None) -> None:
    pool = asyncio.run(asyncpg.create_pool(settings.database_url))
    logger.info("Simulator started — posting a random transfer every 10s")

    async def job() -> None:
        await post_random_transfer(pool)

    schedule.every(10).seconds.do(lambda: asyncio.run(job()))
    deadline = time.monotonic() + duration if duration else None

    def shutdown(*_: object) -> None:
        raise KeyboardInterrupt

    signal.signal(signal.SIGTERM, shutdown)

    try:
        while True:
            schedule.run_pending()
            if deadline and time.monotonic() >= deadline:
                logger.info("Duration elapsed, stopping simulator")
                break
            time.sleep(1)
    except KeyboardInterrupt:
        logger.info("Simulator stopped")
    finally:
        asyncio.run(pool.close())


if __name__ == "__main__":
    parser = argparse.ArgumentParser()
    parser.add_argument("--duration", type=int, default=None, help="Run for N seconds then exit")
    args = parser.parse_args()
    run_loop(duration=args.duration)
