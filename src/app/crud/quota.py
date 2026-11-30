import uuid

from fastapi import HTTPException
from fastapi import status as http_status
from sqlmodel import select
from sqlmodel.ext.asyncio.session import AsyncSession

from app.models.quota import Quota
from app.schemas.quota import QuotaBase


class QuotaCRUD:
    def __init__(self, session: AsyncSession):
        self.session = session

    async def create(self, quota_base: QuotaBase) -> Quota:
        quota = Quota.model_validate(quota_base)
        self.session.add(quota)
        await self.session.commit()
        await self.session.refresh(quota)
        return quota

    async def find(self, quota_id: uuid.UUID) -> Quota | None:
        result = await self.session.exec(select(Quota).where(Quota.quota_id == quota_id))
        return result.one_or_none()

    async def get(self, quota_id: uuid.UUID) -> Quota:
        quota = await self.find(quota_id=quota_id)

        if quota is None:
            raise HTTPException(status_code=http_status.HTTP_404_NOT_FOUND, detail="Could not retrieve quota!")

        return quota

    async def consume(self, quota_id: uuid.UUID) -> Quota:
        quota = await self.get(quota_id=quota_id)

        if quota.count >= quota.max_count:
            raise HTTPException(status_code=http_status.HTTP_429_TOO_MANY_REQUESTS, detail="Quota exceeded!")

        quota.count += 1

        self.session.add(quota)
        await self.session.commit()
        await self.session.refresh(quota)
        return quota
