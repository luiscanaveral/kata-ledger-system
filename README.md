# Ledger System — PoC

Double-entry ledger system with idempotent transaction posting.

## Prerequisites

- Python **3.12+**
- **Docker** & **Docker Compose** (for PostgreSQL + Redis)
- **Task** ([go-task/task](https://taskfile.dev/installation)) — `brew install go-task` on macOS

## Getting started

```sh
task install    # create venv + install dependencies
task up         # start PostgreSQL + Redis
task feed       # insert 1000 sample accounts
task run        # start the API on :8000
task simulate   # start random transfers every 10s
```

## Tasks

| Task         | Description                                    |
| ------------ | ---------------------------------------------- |
| `install`    | Create `.venv` and install all dependencies    |
| `up`         | Start PostgreSQL + Redis via Docker Compose    |
| `down`       | Stop containers                                |
| `reset`      | Destroy volumes and restart fresh              |
| `run`        | Launch uvicorn (hot-reload) on port 8000       |
| `feed`       | Bulk-insert 1000 accounts with random currency |
| `simulate`   | Post a random transfer every 10 seconds        |
| `scenario`   | Full pipeline: lint → format → test → reset → feed → simulate (30s) |
| `test`       | Run pytest                                     |
| `lint`       | Ruff check                                     |
| `fmt`        | Ruff format check                              |

## Project structure

```
├── settings.py         — DATABASE_URL / REDIS_URL via pydantic-settings
├── posting.py          — PostingEngine: idempotency, validation, double-entry rules
├── feed.py             — Seed script (1000 accounts)
├── simulator.py        — Scheduler posting random transfers every 10s
├── api/
│   ├── __init__.py
│   ├── deps.py         — FastAPI dependency (PoolDep)
│   ├── main.py         — FastAPI app wiring with lifespan
│   └── routes/
│       ├── accounts.py     — POST/GET /accounts
│       ├── transactions.py — POST/GET /transactions
│       └── balances.py     — GET /accounts/{id}/balance
└── db/
    ├── __init__.py
    ├── cache.py        — Redis idempotency cache
    ├── connection.py   — asyncpg pool singleton
    └── models.py       — Pydantic schemas (Account, Transaction, Entry, Balance)
```

## API endpoints

| Method | Path                         | Description                        |
| ------ | ---------------------------- | ---------------------------------- |
| POST   | `/accounts`                  | Create a new account               |
| GET    | `/accounts`                  | List all accounts                  |
| GET    | `/accounts/{id}`             | Get account by ID                  |
| GET    | `/accounts/{id}/balance`     | Get computed balance               |
| POST   | `/transactions`              | Post a transaction (idempotent)    |
| GET    | `/transactions`              | List all transactions with entries |
| GET    | `/transactions/{id}`         | Get transaction by ID              |
