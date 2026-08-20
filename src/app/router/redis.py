from fastapi import APIRouter, Depends, HTTPException
from fastapi import status as http_status
from redis.asyncio import Redis

from app.cache import get_redis

router = APIRouter()


@router.post("/", status_code=201)
async def create_redis_item(key: str, value: str, client: Redis = Depends(get_redis)) -> None:
    await client.set(key, value)


@router.get("/", status_code=200, response_model=str)
async def get_redis_item(key: str, client: Redis = Depends(get_redis)) -> str:
    value = await client.get(key)

    if value is None:
        raise HTTPException(status_code=http_status.HTTP_404_NOT_FOUND, detail="Could not retrieve item!")

    return value.decode("utf-8")


@router.put("/", status_code=200)
async def update_redis_item(key: str, value: str, client: Redis = Depends(get_redis)) -> None:
    await client.set(key, value)


@router.delete("/", status_code=200)
async def delete_redis_item(key: str, client: Redis = Depends(get_redis)) -> None:
    await client.delete(key)
