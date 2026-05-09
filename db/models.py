from datetime import datetime
from uuid import UUID, uuid4

from pydantic import BaseModel, Field


class AccountCreate(BaseModel):
    currency: str = Field(min_length=3, max_length=10, pattern=r"^[A-Z]{3,10}$")


class Account(BaseModel):
    id: UUID
    currency: str
    created_at: datetime


class EntryCreate(BaseModel):
    account_id: UUID
    amount: str
    direction: str = Field(pattern=r"^(debit|credit)$")


class TransactionCreate(BaseModel):
    idempotency_key: str = Field(default_factory=lambda: str(uuid4()))
    reference: str | None = None
    entries: list[EntryCreate] = Field(min_length=2)


class Entry(BaseModel):
    id: UUID
    transaction_id: UUID
    account_id: UUID
    amount: str
    direction: str
    created_at: datetime


class Transaction(BaseModel):
    id: UUID
    idempotency_key: str
    reference: str | None
    created_at: datetime
    entries: list[Entry]


class Balance(BaseModel):
    account_id: UUID
    currency: str
    balance: str
