from contextlib import asynccontextmanager

from fastapi import FastAPI

from api.routes import accounts, balances, transactions
from db.cache import close_client as close_redis
from db.connection import close_pool


@asynccontextmanager
async def lifespan(app: FastAPI):
    yield
    await close_pool()
    await close_redis()


app = FastAPI(title="Ledger System", version="0.1.0", lifespan=lifespan)
app.include_router(accounts.router)
app.include_router(transactions.router)
app.include_router(balances.router)
