import redis.asyncio as redis

from app.config import settings

# One pool and one client for the whole process: creating a client per request
# and closing it would tear the connection pool down with it.
redis_pool = redis.ConnectionPool.from_url(
    settings.redis_url,
    max_connections=settings.redis_max_connections,
)
redis_client = redis.Redis(connection_pool=redis_pool)


async def get_redis() -> redis.Redis:
    return redis_client


async def dispose_redis() -> None:
    await redis_client.aclose()
    await redis_pool.aclose()
