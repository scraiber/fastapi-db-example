import uuid

from fastapi import APIRouter, Depends
from sqlmodel.ext.asyncio.session import AsyncSession

from app.crud.account import AccountCRUD
from app.db import get_primary_session, get_replica_session
from app.models.account import Account
from app.schemas.account import AccountBase, TransferRequest

router = APIRouter()


@router.post("/", status_code=201, response_model=Account)
async def create_account(account_base: AccountBase, session: AsyncSession = Depends(get_primary_session)) -> Account:
    return await AccountCRUD(session=session).create(account_base=account_base)


@router.get("/", status_code=200, response_model=Account)
async def get_account(account_id: uuid.UUID, session: AsyncSession = Depends(get_replica_session)) -> Account:
    return await AccountCRUD(session=session).get(account_id=account_id)


@router.post("/transfer", status_code=200, response_model=list[Account])
async def transfer(
    transfer_request: TransferRequest,
    session: AsyncSession = Depends(get_primary_session),
) -> list[Account]:
    return await AccountCRUD(session=session).transfer(transfer_request=transfer_request)
