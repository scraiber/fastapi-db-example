from fastapi import APIRouter, Depends, HTTPException
from fastapi import status as http_status
from redis.asyncio import Redis
from sqlalchemy import text
from sqlmodel.ext.asyncio.session import AsyncSession

from app.cache import get_redis
from app.db import get_primary_session, get_replica_session

router = APIRouter()


@router.get("/live", status_code=200)
async def live() -> dict[str, str]:
    return {"status": "ok"}


@router.get("/ready", status_code=200)
async def ready(
    primary: AsyncSession = Depends(get_primary_session),
    replica: AsyncSession = Depends(get_replica_session),
    client: Redis = Depends(get_redis),
) -> dict[str, str]:
    try:
        await primary.exec(text("SELECT 1"))
        await replica.exec(text("SELECT 1"))
        await client.ping()
    except Exception as ex:
        raise HTTPException(
            status_code=http_status.HTTP_503_SERVICE_UNAVAILABLE,
            detail="Dependencies are not reachable",
        ) from ex

    return {"status": "ready"}
