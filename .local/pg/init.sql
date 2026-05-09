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