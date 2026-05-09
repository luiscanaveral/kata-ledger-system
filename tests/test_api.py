from __future__ import annotations

from typing import Any

import pytest
from httpx import AsyncClient


@pytest.mark.asyncio
async def test_create_account(client: AsyncClient) -> None:
    resp = await client.post("/accounts", json={"currency": "USD"})
    assert resp.status_code == 201
    data = resp.json()
    assert data["currency"] == "USD"
    assert "id" in data


@pytest.mark.asyncio
async def test_list_accounts(
    client: AsyncClient, account_a: dict[str, Any], account_b: dict[str, Any]
) -> None:
    resp = await client.get("/accounts")
    assert resp.status_code == 200
    data = resp.json()
    assert len(data) >= 2


@pytest.mark.asyncio
async def test_create_transaction(
    client: AsyncClient, account_a: dict[str, Any], account_b: dict[str, Any]
) -> None:
    resp = await client.post(
        "/transactions",
        json={
            "entries": [
                {"account_id": account_a["id"], "amount": "100.00", "direction": "debit"},
                {"account_id": account_b["id"], "amount": "100.00", "direction": "credit"},
            ],
        },
    )
    assert resp.status_code == 201
    data = resp.json()
    assert len(data["entries"]) == 2


@pytest.mark.asyncio
async def test_idempotency(
    client: AsyncClient, account_a: dict[str, Any], account_b: dict[str, Any]
) -> None:
    key = "unique-key-123"
    payload = {
        "idempotency_key": key,
        "entries": [
            {"account_id": account_a["id"], "amount": "50.00", "direction": "debit"},
            {"account_id": account_b["id"], "amount": "50.00", "direction": "credit"},
        ],
    }
    resp1 = await client.post("/transactions", json=payload)
    assert resp1.status_code == 201

    resp2 = await client.post("/transactions", json=payload)
    assert resp2.status_code == 422
    assert "duplicate" in resp2.json()["detail"].lower()


@pytest.mark.asyncio
async def test_retry_three_times_rejected(
    client: AsyncClient, account_a: dict[str, Any], account_b: dict[str, Any]
) -> None:
    key = "retry-key-999"
    payload = {
        "idempotency_key": key,
        "entries": [
            {"account_id": account_a["id"], "amount": "10.00", "direction": "debit"},
            {"account_id": account_b["id"], "amount": "10.00", "direction": "credit"},
        ],
    }

    resp = await client.post("/transactions", json=payload)
    assert resp.status_code == 201

    for i in range(3):
        resp = await client.post("/transactions", json=payload)
        assert resp.status_code == 422, f"retry {i + 1} should be rejected"
        assert "duplicate" in resp.json()["detail"].lower()

    balance = await client.get(f"/accounts/{account_a['id']}/balance")
    assert balance.json()["balance"] == "10.00"


@pytest.mark.asyncio
async def test_unbalanced_entries_rejected(
    client: AsyncClient, account_a: dict[str, Any], account_b: dict[str, Any]
) -> None:
    resp = await client.post(
        "/transactions",
        json={
            "entries": [
                {"account_id": account_a["id"], "amount": "100.00", "direction": "debit"},
                {"account_id": account_b["id"], "amount": "99.00", "direction": "credit"},
            ],
        },
    )
    assert resp.status_code == 422
    assert "balance" in resp.json()["detail"].lower()


@pytest.mark.asyncio
async def test_balance_computation(
    client: AsyncClient, account_a: dict[str, Any], account_b: dict[str, Any]
) -> None:
    await client.post(
        "/transactions",
        json={
            "entries": [
                {"account_id": account_a["id"], "amount": "200.00", "direction": "debit"},
                {"account_id": account_b["id"], "amount": "200.00", "direction": "credit"},
            ],
        },
    )
    await client.post(
        "/transactions",
        json={
            "entries": [
                {"account_id": account_b["id"], "amount": "50.00", "direction": "debit"},
                {"account_id": account_a["id"], "amount": "50.00", "direction": "credit"},
            ],
        },
    )

    resp_a = await client.get(f"/accounts/{account_a['id']}/balance")
    assert resp_a.json()["balance"] == "150.00"

    resp_b = await client.get(f"/accounts/{account_b['id']}/balance")
    assert resp_b.json()["balance"] == "-150.00"


@pytest.mark.asyncio
async def test_missing_account_rejected(client: AsyncClient) -> None:
    resp = await client.post(
        "/transactions",
        json={
            "entries": [
                {
                    "account_id": "00000000-0000-0000-0000-000000000001",
                    "amount": "10.00",
                    "direction": "debit",
                },
                {
                    "account_id": "00000000-0000-0000-0000-000000000002",
                    "amount": "10.00",
                    "direction": "credit",
                },
            ],
        },
    )
    assert resp.status_code == 422
    assert "not found" in resp.json()["detail"].lower()


@pytest.mark.asyncio
async def test_currency_mismatch_rejected(client: AsyncClient, account_a: dict[str, Any]) -> None:
    resp_eur = await client.post("/accounts", json={"currency": "EUR"})
    eur = resp_eur.json()

    resp = await client.post(
        "/transactions",
        json={
            "entries": [
                {"account_id": account_a["id"], "amount": "10.00", "direction": "debit"},
                {"account_id": eur["id"], "amount": "10.00", "direction": "credit"},
            ],
        },
    )
    assert resp.status_code == 422
    assert "mismatch" in resp.json()["detail"].lower()
