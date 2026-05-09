# Architecture

## Layer diagram

```
                 ┌─────────────────────┐
                 │   API Layer         │
                 │ (idempotent POST)  │
                 └─────────┬───────────┘
                           │
                 ┌─────────▼───────────┐
                 │  Posting Engine     │
                 │ (validation + rules)│
                 └─────────┬───────────┘
                           │
         ┌─────────────────▼─────────────────┐
         │         Ledger Storage            │
         │  - transactions                  │
         │  - entries (append-only)         │
         │  - accounts                     │
         └─────────────────┬─────────────────┘
                           │
                 ┌─────────▼───────────┐
                 │  Balance Cache      │
                 │ (optional, derived) │
                 └─────────┬───────────┘
                           │
                 ┌─────────▼───────────┐
                 │ Reconciliation      │
                 │ (external systems)  │
                 └─────────────────────┘
```

## C4 model — System Context

```mermaid
C4Context
  title System Context — Ledger System

  Person(client, "External Client", "A user or automated system posting transactions")
  System(ledger, "Ledger System", "Handles idempotent double-entry transaction posting")
  System_Ext(pg, "PostgreSQL", "Append-only ledger storage")
  System_Ext(redis, "Redis", "Idempotency cache")

  Rel(client, ledger, "POST /transactions, GET /balances")
  Rel(ledger, pg, "Reads/Writes accounts, transactions, entries")
  BiRel(ledger, redis, "Caches idempotency keys")
```

## C4 model — Container diagram

```mermaid
C4Container
  title Container Diagram — Ledger System

  Person(client, "External Client", "API consumer")

  Container_Boundary(api, "API Layer") {
    Container(fastapi, "FastAPI Application", "Python 3.12, uvicorn", "Exposes REST endpoints")
    Container(posting, "Posting Engine", "Python", "Validates entries, enforces double-entry balance")
  }

  Container_Boundary(db, "Data Layer") {
    ContainerDb(pg, "PostgreSQL 16", "SQL", "Stores accounts, transactions, entries")
    ContainerDb(redis, "Redis 7", "Key-Value", "Idempotency key lookup")
  }

  Rel(client, fastapi, "HTTP JSON")
  Rel(fastapi, posting, "Delegates posting logic")
  Rel(posting, pg, "asyncpg, transactional reads/writes")
  Rel(fastapi, pg, "asyncpg, read-only queries")
```

## C4 model — Transaction flow

```mermaid
C4Dynamic
  title Transaction Posting Flow

  Person(client, "Client", "HTTP caller")

  System_Boundary(ledger, "Ledger System") {
    Component(api, "POST /transactions", "FastAPI route")
    Component(engine, "PostingEngine.post()", "Domain service")
    ComponentDb(pg, "PostgreSQL", "Ledger storage")
    ComponentDb(redis, "Redis", "Idempotency cache")
  }

  Rel(client, api, "1: POST body (idempotency_key, entries)")
  Rel(api, engine, "2: TransactionCreate payload")
  Rel(engine, redis, "3: EXISTS idem:<key> ? (fast check)")
  Rel(engine, pg, "4: BEGIN transaction")
  Rel(engine, pg, "5: SELECT id FROM transactions WHERE idempotency_key = ?")
  Rel(engine, pg, "6: SELECT id, currency FROM accounts WHERE id IN (...)")
  Rel(engine, pg, "7: Validate: debits == credits, same currency, amounts > 0")
  Rel(engine, pg, "8: INSERT INTO transactions")
  Rel(engine, pg, "9: INSERT INTO entries (x2)")
  Rel(engine, pg, "10: COMMIT")
  Rel(engine, redis, "11: SETEX idem:<key> (24h TTL)")
  Rel(api, client, "12: 201 { transaction_id, entries }")
  UpdateRelStyle(engine, pg, $offsetY="-40")
```

## Database schema

```sql
CREATE TABLE accounts (
    id UUID PRIMARY KEY,
    currency VARCHAR(10) NOT NULL,
    created_at TIMESTAMP NOT NULL DEFAULT now()
);

CREATE TABLE transactions (
    id UUID PRIMARY KEY,
    idempotency_key VARCHAR(255) UNIQUE NOT NULL,
    reference TEXT,
    created_at TIMESTAMP NOT NULL DEFAULT now()
);

CREATE TABLE entries (
    id UUID PRIMARY KEY,
    transaction_id UUID REFERENCES transactions(id),
    account_id UUID REFERENCES accounts(id),
    amount NUMERIC(20, 8) NOT NULL,
    direction VARCHAR(6) CHECK (direction IN ('debit', 'credit')),
    created_at TIMESTAMP NOT NULL DEFAULT now()
);
```

## Key invariants

- **Idempotency** — `idempotency_key` is UNIQUE; duplicate keys are rejected before any writes
- **Atomicity** — posting runs inside a DB transaction; partial failures roll back everything
- **Double-entry** — every transaction must have `sum(debits) == sum(credits)`
- **Currency consistency** — all entries in a transaction must share the same currency
- **Append-only** — entries are never updated or deleted; balances are derived via live sum
