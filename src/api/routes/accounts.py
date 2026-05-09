from uuid import UUID, uuid4

from fastapi import APIRouter, HTTPException

from src.api.deps import PoolDep
from src.db.models import Account, AccountCreate

router = APIRouter(prefix="/accounts", tags=["accounts"])


@router.post("", response_model=Account, status_code=201)
async def create_account(body: AccountCreate, pool: PoolDep):
    account_id = uuid4()
    async with pool.acquire() as conn:
        row = await conn.fetchrow(
            "INSERT INTO accounts (id, currency) VALUES ($1, $2) "
            "RETURNING id, currency, created_at",
            account_id,
            body.currency,
        )
    return Account(**row)


@router.get("", response_model=list[Account])
async def list_accounts(pool: PoolDep):
    async with pool.acquire() as conn:
        rows = await conn.fetch("SELECT id, currency, created_at FROM accounts ORDER BY created_at")
    return [Account(**r) for r in rows]


@router.get("/{account_id}", response_model=Account)
async def get_account(account_id: UUID, pool: PoolDep):
    async with pool.acquire() as conn:
        row = await conn.fetchrow(
            "SELECT id, currency, created_at FROM accounts WHERE id = $1",
            account_id,
        )
    if row is None:
        raise HTTPException(status_code=404, detail="Account not found")
    return Account(**row)
