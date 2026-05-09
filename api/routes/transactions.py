from uuid import UUID

from fastapi import APIRouter, HTTPException

from api.deps import PoolDep
from db.models import Transaction, TransactionCreate
from posting import PostingEngine, PostingError

router = APIRouter(prefix="/transactions", tags=["transactions"])


@router.post("", status_code=201)
async def create_transaction(body: TransactionCreate, pool: PoolDep):
    async with pool.acquire() as conn:
        engine = PostingEngine(conn, use_redis=True)
        try:
            result = await engine.post(body)
        except PostingError as e:
            raise HTTPException(status_code=422, detail=str(e))
    return result


@router.get("", response_model=list[Transaction])
async def list_transactions(pool: PoolDep):
    async with pool.acquire() as conn:
        rows = await conn.fetch(
            "SELECT id, idempotency_key, reference, created_at "
            "FROM transactions ORDER BY created_at"
        )
        transactions = []
        for row in rows:
            entries = await conn.fetch(
                "SELECT id, transaction_id, account_id, amount::text, "
                "direction, created_at "
                "FROM entries WHERE transaction_id = $1 ORDER BY created_at",
                row["id"],
            )
            transactions.append(
                Transaction(
                    id=row["id"],
                    idempotency_key=row["idempotency_key"],
                    reference=row["reference"],
                    created_at=row["created_at"],
                    entries=[dict(e) for e in entries],
                )
            )
    return transactions


@router.get("/{transaction_id}", response_model=Transaction)
async def get_transaction(transaction_id: UUID, pool: PoolDep):
    async with pool.acquire() as conn:
        row = await conn.fetchrow(
            "SELECT id, idempotency_key, reference, created_at FROM transactions WHERE id = $1",
            transaction_id,
        )
        if row is None:
            raise HTTPException(status_code=404, detail="Transaction not found")
        entries = await conn.fetch(
            "SELECT id, transaction_id, account_id, amount::text, "
            "direction, created_at "
            "FROM entries WHERE transaction_id = $1 ORDER BY created_at",
            row["id"],
        )
    return Transaction(
        id=row["id"],
        idempotency_key=row["idempotency_key"],
        reference=row["reference"],
        created_at=row["created_at"],
        entries=[dict(e) for e in entries],
    )
