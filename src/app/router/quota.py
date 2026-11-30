import uuid

from fastapi import APIRouter, Depends
from sqlmodel.ext.asyncio.session import AsyncSession

from app.crud.quota import QuotaCRUD
from app.db import get_primary_session, get_replica_session
from app.models.quota import Quota
from app.schemas.quota import QuotaBase

router = APIRouter()


@router.post("/", status_code=201, response_model=Quota)
async def create_quota(quota_base: QuotaBase, session: AsyncSession = Depends(get_primary_session)) -> Quota:
    return await QuotaCRUD(session=session).create(quota_base=quota_base)


@router.get("/", status_code=200, response_model=Quota)
async def get_quota(quota_id: uuid.UUID, session: AsyncSession = Depends(get_replica_session)) -> Quota:
    return await QuotaCRUD(session=session).get(quota_id=quota_id)


@router.post("/consume", status_code=200, response_model=Quota)
async def consume_quota(quota_id: uuid.UUID, session: AsyncSession = Depends(get_primary_session)) -> Quota:
    return await QuotaCRUD(session=session).consume(quota_id=quota_id)
