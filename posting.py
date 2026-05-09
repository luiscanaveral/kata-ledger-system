from __future__ import annotations

from decimal import Decimal
from uuid import UUID, uuid4

import asyncpg

from db.models import TransactionCreate


class PostingError(Exception):
    pass


class PostingEngine:
    def __init__(self, conn: asyncpg.Connection, use_redis: bool = False):
        self._conn = conn
        self._redis = use_redis

    async def post(self, payload: TransactionCreate) -> dict:
        if self._redis:
            from db.cache import check_idempotency

            if await check_idempotency(payload.idempotency_key):
                raise PostingError(f"Duplicate idempotency_key: {payload.idempotency_key}")

        async with self._conn.transaction():
            await self._check_idempotency(payload.idempotency_key)
            accounts = await self._resolve_accounts(payload)
            self._validate_entries(payload, accounts)
            result = await self._persist(payload, accounts)

        if self._redis:
            from db.cache import mark_idempotency

            await mark_idempotency(payload.idempotency_key)

        return result

    async def _check_idempotency(self, key: str) -> None:
        row = await self._conn.fetchrow(
            "SELECT id FROM transactions WHERE idempotency_key = $1", key
        )
        if row is not None:
            raise PostingError(f"Duplicate idempotency_key: {key}")

    async def _resolve_accounts(self, payload: TransactionCreate) -> dict[UUID, str]:
        ids = list({e.account_id for e in payload.entries})
        rows = await self._conn.fetch("SELECT id, currency FROM accounts WHERE id = ANY($1)", ids)
        result = {row["id"]: row["currency"] for row in rows}
        missing = set(ids) - set(result)
        if missing:
            raise PostingError(f"Accounts not found: {missing}")
        return result

    def _validate_entries(self, payload: TransactionCreate, accounts: dict[UUID, str]) -> None:
        currency = None
        total = Decimal("0")

        for entry in payload.entries:
            acct_currency = accounts[entry.account_id]
            if currency is None:
                currency = acct_currency
            elif acct_currency != currency:
                raise PostingError(f"Currency mismatch: {acct_currency} != {currency}")

            amount = Decimal(entry.amount)
            if amount <= 0:
                raise PostingError("Amount must be positive")

            if entry.direction == "debit":
                total += amount
            else:
                total -= amount

        if total != 0:
            raise PostingError(f"Entries do not balance: debits != credits (delta={total})")

    async def _persist(self, payload: TransactionCreate, accounts: dict[UUID, str]) -> dict:
        txn_id = uuid4()
        await self._conn.execute(
            "INSERT INTO transactions (id, idempotency_key, reference) VALUES ($1, $2, $3)",
            txn_id,
            payload.idempotency_key,
            payload.reference,
        )

        entry_rows = []
        for e in payload.entries:
            entry_id = uuid4()
            await self._conn.execute(
                "INSERT INTO entries (id, transaction_id, account_id, amount, direction) "
                "VALUES ($1, $2, $3, $4, $5)",
                entry_id,
                txn_id,
                e.account_id,
                e.amount,
                e.direction,
            )
            entry_rows.append(
                {
                    "id": str(entry_id),
                    "transaction_id": str(txn_id),
                    "account_id": str(e.account_id),
                    "amount": e.amount,
                    "direction": e.direction,
                }
            )

        return {
            "id": str(txn_id),
            "idempotency_key": payload.idempotency_key,
            "reference": payload.reference,
            "entries": entry_rows,
        }
