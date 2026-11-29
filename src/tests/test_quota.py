import uuid

import sqlalchemy

from app.models.quota import Quota
from tests.helper_functions import wait_for_replica


async def get_count(session, quota_id: str) -> int:
    statement = sqlalchemy.select(Quota.count).where(Quota.quota_id == uuid.UUID(quota_id))
    return (await session.exec(statement)).scalar_one()


async def create_quota(client, name: str, max_count: int) -> str:
    response = await client.post("/quota/", json={"name": name, "max_count": max_count})
    assert response.status_code == 201
    return response.json()["quota_id"]


async def test_quota_add(client, session):
    response = await client.post("/quota/", json={"name": "api-calls", "max_count": 5})
    assert response.status_code == 201
    assert response.json()["name"] == "api-calls"
    assert response.json()["max_count"] == 5
    assert response.json()["count"] == 0

    assert await get_count(session, response.json()["quota_id"]) == 0


async def test_quota_get(client, session):
    quota_id = await create_quota(client, "api-calls", 5)
    await wait_for_replica()

    response = await client.get(f"/quota/?quota_id={quota_id}")
    assert response.status_code == 200
    assert response.json()["name"] == "api-calls"
    assert response.json()["max_count"] == 5

    # Search for a non-existing quota
    response = await client.get(f"/quota/?quota_id={uuid.uuid4()}")
    assert response.status_code == 404
    assert response.json() == {"detail": "Could not retrieve quota!"}


async def test_quota_consume(client, session):
    quota_id = await create_quota(client, "api-calls", 2)

    response = await client.post(f"/quota/consume?quota_id={quota_id}")
    assert response.status_code == 200
    assert response.json()["count"] == 1

    response = await client.post(f"/quota/consume?quota_id={quota_id}")
    assert response.status_code == 200
    assert response.json()["count"] == 2
    assert await get_count(session, quota_id) == 2

    # The limit has been reached
    response = await client.post(f"/quota/consume?quota_id={quota_id}")
    assert response.status_code == 429
    assert response.json() == {"detail": "Quota exceeded!"}
    assert await get_count(session, quota_id) == 2

    # Consume a non-existing quota
    response = await client.post(f"/quota/consume?quota_id={uuid.uuid4()}")
    assert response.status_code == 404
    assert response.json() == {"detail": "Could not retrieve quota!"}
