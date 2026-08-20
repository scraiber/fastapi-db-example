import asyncio
import random
import string

from sqlalchemy import text

from app.cache import redis_client
from app.db import primary_engine, replica_engine


def generate_random_string(k: int = 10) -> str:
    return "".join(random.choices(string.ascii_lowercase, k=k))


async def create_redis_record(key: str, value: str) -> None:
    await redis_client.set(key, value)


async def get_redis_record(key: str) -> bytes | None:
    return await redis_client.get(key)


async def wait_for_replica(timeout_seconds: float = 5.0) -> None:
    """Block until the replica has replayed everything the primary has written.

    Streaming replication is asynchronous, so a read-your-own-write assertion
    would otherwise be a race.
    """
    async with primary_engine.connect() as conn:
        target = (await conn.exec_driver_sql("SELECT pg_current_wal_lsn()")).scalar_one()

    statement = text("SELECT pg_last_wal_replay_lsn() >= CAST(:target AS pg_lsn)")
    try:
        async with asyncio.timeout(timeout_seconds):
            while True:
                async with replica_engine.connect() as conn:
                    if (await conn.execute(statement, {"target": target})).scalar_one():
                        return
                await asyncio.sleep(0.02)
    except TimeoutError:
        raise AssertionError(f"replica did not catch up with {target} within {timeout_seconds}s") from None
