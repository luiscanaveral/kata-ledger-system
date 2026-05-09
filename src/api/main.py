from contextlib import asynccontextmanager

from fastapi import FastAPI

from src.api.routes import accounts, balances, transactions
from src.db.connection import close_pool


@asynccontextmanager
async def lifespan(app: FastAPI):
    yield
    await close_pool()


app = FastAPI(title="Ledger System", version="0.1.0", lifespan=lifespan)
app.include_router(accounts.router)
app.include_router(transactions.router)
app.include_router(balances.router)
