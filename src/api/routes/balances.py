from decimal import Decimal
from uuid import UUID

from fastapi import APIRouter, HTTPException

from src.api.deps import PoolDep
from src.db.models import Balance

router = APIRouter(prefix="/accounts", tags=["balances"])


@router.get("/{account_id}/balance", response_model=Balance)
async def get_balance(account_id: UUID, pool: PoolDep):
    async with pool.acquire() as conn:
        account = await conn.fetchrow("SELECT id, currency FROM accounts WHERE id = $1", account_id)
        if account is None:
            raise HTTPException(status_code=404, detail="Account not found")

        rows = await conn.fetch(
            "SELECT amount, direction FROM entries WHERE account_id = $1",
            account_id,
        )

    balance = Decimal("0")
    for row in rows:
        amount = Decimal(row["amount"])
        if row["direction"] == "debit":
            balance += amount
        else:
            balance -= amount

    return Balance(
        account_id=account_id,
        currency=account["currency"],
        balance=str(balance),
    )
