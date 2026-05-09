from __future__ import annotations

import redis.asyncio as aioredis

from settings import settings

client: aioredis.Redis | None = None
_IDEM_TTL = 86400  # 24 hours


async def get_client() -> aioredis.Redis:
    global client
    if client is None:
        client = aioredis.from_url(settings.redis_url, decode_responses=True)
    return client


async def close_client() -> None:
    global client
    if client is not None:
        await client.aclose()
        client = None


def _idem_key(key: str) -> str:
    return f"idem:{key}"


async def check_idempotency(key: str) -> bool:
    try:
        r = await get_client()
        return await r.exists(_idem_key(key)) > 0
    except Exception:
        return False


async def mark_idempotency(key: str) -> None:
    try:
        r = await get_client()
        await r.setex(_idem_key(key), _IDEM_TTL, "1")
    except Exception:
        pass
