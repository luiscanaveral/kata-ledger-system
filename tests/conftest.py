from __future__ import annotations

from collections.abc import AsyncGenerator
from typing import Any

import asyncpg
import pytest_asyncio
from httpx import ASGITransport, AsyncClient

from src.api.main import app
from src.settings import settings

pytest_plugins = ("pytest_asyncio",)


@pytest_asyncio.fixture(scope="session")
async def db_pool() -> AsyncGenerator[asyncpg.Pool, Any]:
    pool = await asyncpg.create_pool(settings.database_url)
    yield pool
    await pool.close()


@pytest_asyncio.fixture(autouse=True)
async def clean_db(db_pool: asyncpg.Pool) -> AsyncGenerator[None, Any]:
    yield
    async with db_pool.acquire() as conn:
        await conn.execute("DELETE FROM entries")
        await conn.execute("DELETE FROM transactions")
        await conn.execute("DELETE FROM accounts")


@pytest_asyncio.fixture(scope="session")
def anyio_backend() -> str:
    return "asyncio"


@pytest_asyncio.fixture
async def client() -> AsyncGenerator[AsyncClient, Any]:
    transport = ASGITransport(app=app)
    async with AsyncClient(transport=transport, base_url="http://test") as ac:
        yield ac


@pytest_asyncio.fixture
async def account_a(client: AsyncClient) -> dict[str, Any]:
    resp = await client.post("/accounts", json={"currency": "USD"})
    return resp.json()


@pytest_asyncio.fixture
async def account_b(client: AsyncClient) -> dict[str, Any]:
    resp = await client.post("/accounts", json={"currency": "USD"})
    return resp.json()
