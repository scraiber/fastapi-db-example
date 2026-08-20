import uuid

import sqlalchemy

from app.models.user import User
from tests.helper_functions import wait_for_replica


async def count_users(session, *conditions) -> int:
    statement = sqlalchemy.select(sqlalchemy.func.count()).select_from(User).where(*conditions)
    return (await session.exec(statement)).scalar_one()


async def test_user_add(client, session):
    assert await count_users(session) == 0

    response = await client.post("/user/", json={"first_name": "John", "last_name": "Smith"})
    assert response.status_code == 201

    assert await count_users(session, User.first_name == "John", User.last_name == "Smith") == 1
    assert await count_users(session) == 1

    statement = sqlalchemy.select(User).where(User.first_name == "John", User.last_name == "Smith")
    user = (await session.exec(statement)).scalars().one()
    assert user.first_name == "John"
    assert user.last_name == "Smith"
    assert user.color_theme == "light"


async def test_user_get(client, session):
    response = await client.post("/user/", json={"first_name": "John", "last_name": "Smith"})
    user_id = response.json()["user_id"]
    await wait_for_replica()

    response = await client.get(f"/user/?user_id={user_id}")
    assert response.status_code == 200
    assert response.json()["first_name"] == "John"
    assert response.json()["last_name"] == "Smith"
    assert response.json()["color_theme"] == "light"

    # Search for a non-existing user
    response = await client.get(f"/user/?user_id={uuid.uuid4()}")
    assert response.status_code == 404
    assert response.json() == {"detail": "Could not retrieve user!"}


async def test_user_get_all(client, session):
    await client.post("/user/", json={"first_name": "John", "last_name": "Smith"})
    await client.post("/user/", json={"first_name": "Alice", "last_name": "Griffith"})
    await wait_for_replica()

    response = await client.get("/user/all")
    assert response.status_code == 200
    assert len(response.json()) == 2


async def test_user_put(client, session):
    response = await client.post("/user/", json={"first_name": "John", "last_name": "Smith"})
    user_id = response.json()["user_id"]

    payload = {"first_name": "Johnny", "last_name": "Smith", "color_theme": "dark"}
    response = await client.put(f"/user/?user_id={user_id}", json=payload)
    assert response.status_code == 200
    assert response.json()["first_name"] == "Johnny"
    assert response.json()["last_name"] == "Smith"
    assert response.json()["color_theme"] == "dark"

    statement = sqlalchemy.select(User).where(User.user_id == uuid.UUID(user_id))
    user = (await session.exec(statement)).scalars().one()
    assert user.first_name == "Johnny"
    assert user.last_name == "Smith"
    assert user.color_theme == "dark"

    # Modify a non-existing user
    response = await client.put(f"/user/?user_id={uuid.uuid4()}", json=payload)
    assert response.status_code == 404
    assert response.json() == {"detail": "Could not retrieve user!"}


async def test_user_delete(client, session):
    response = await client.post("/user/", json={"first_name": "John", "last_name": "Smith"})
    user_id = response.json()["user_id"]
    assert await count_users(session) == 1

    response = await client.delete(f"/user/?user_id={user_id}")
    assert response.status_code == 200
    assert await count_users(session) == 0

    # Delete a non-existing user
    response = await client.delete(f"/user/?user_id={uuid.uuid4()}")
    assert response.status_code == 404
    assert response.json() == {"detail": "Could not retrieve user!"}
