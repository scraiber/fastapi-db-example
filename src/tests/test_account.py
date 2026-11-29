import uuid

import sqlalchemy

from app.models.account import Account
from tests.helper_functions import wait_for_replica


async def get_balance(session, account_id: str) -> int:
    statement = sqlalchemy.select(Account.balance).where(Account.account_id == uuid.UUID(account_id))
    return (await session.exec(statement)).scalar_one()


async def create_account(client, owner_name: str, balance: int) -> str:
    response = await client.post("/account/", json={"owner_name": owner_name, "balance": balance})
    assert response.status_code == 201
    return response.json()["account_id"]


async def test_account_add(client, session):
    response = await client.post("/account/", json={"owner_name": "John", "balance": 100})
    assert response.status_code == 201
    assert response.json()["owner_name"] == "John"
    assert response.json()["balance"] == 100

    assert await get_balance(session, response.json()["account_id"]) == 100


async def test_account_get(client, session):
    account_id = await create_account(client, "John", 100)
    await wait_for_replica()

    response = await client.get(f"/account/?account_id={account_id}")
    assert response.status_code == 200
    assert response.json()["owner_name"] == "John"
    assert response.json()["balance"] == 100

    # Search for a non-existing account
    response = await client.get(f"/account/?account_id={uuid.uuid4()}")
    assert response.status_code == 404
    assert response.json() == {"detail": "Could not retrieve account!"}


async def test_account_transfer(client, session):
    john_id = await create_account(client, "John", 100)
    alice_id = await create_account(client, "Alice", 50)

    payload = {"from_account_id": john_id, "to_account_id": alice_id, "amount": 30}
    response = await client.post("/account/transfer", json=payload)
    assert response.status_code == 200
    assert [account["balance"] for account in response.json()] == [70, 80]

    assert await get_balance(session, john_id) == 70
    assert await get_balance(session, alice_id) == 80


async def test_account_transfer_errors(client, session):
    john_id = await create_account(client, "John", 100)
    alice_id = await create_account(client, "Alice", 50)

    # Not enough money on the source account
    payload = {"from_account_id": john_id, "to_account_id": alice_id, "amount": 500}
    response = await client.post("/account/transfer", json=payload)
    assert response.status_code == 400
    assert response.json() == {"detail": "Insufficient funds!"}
    assert await get_balance(session, john_id) == 100
    assert await get_balance(session, alice_id) == 50

    # Transfer to the same account
    payload = {"from_account_id": john_id, "to_account_id": john_id, "amount": 10}
    response = await client.post("/account/transfer", json=payload)
    assert response.status_code == 400
    assert response.json() == {"detail": "Cannot transfer to the same account!"}

    # Transfer to a non-existing account
    payload = {"from_account_id": john_id, "to_account_id": str(uuid.uuid4()), "amount": 10}
    response = await client.post("/account/transfer", json=payload)
    assert response.status_code == 404
    assert response.json() == {"detail": "Could not retrieve account!"}
