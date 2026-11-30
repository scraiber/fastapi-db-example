import uuid

from fastapi import HTTPException
from fastapi import status as http_status
from sqlmodel import select
from sqlmodel.ext.asyncio.session import AsyncSession

from app.models.account import Account
from app.schemas.account import AccountBase, TransferRequest


class AccountCRUD:
    def __init__(self, session: AsyncSession):
        self.session = session

    async def create(self, account_base: AccountBase) -> Account:
        account = Account.model_validate(account_base)
        self.session.add(account)
        await self.session.commit()
        await self.session.refresh(account)
        return account

    async def find(self, account_id: uuid.UUID) -> Account | None:
        result = await self.session.exec(select(Account).where(Account.account_id == account_id))
        return result.one_or_none()

    async def get(self, account_id: uuid.UUID) -> Account:
        account = await self.find(account_id=account_id)

        if account is None:
            raise HTTPException(status_code=http_status.HTTP_404_NOT_FOUND, detail="Could not retrieve account!")

        return account

    async def lock(self, account_id: uuid.UUID) -> Account:
        result = await self.session.exec(select(Account).where(Account.account_id == account_id).with_for_update())
        account = result.one_or_none()

        if account is None:
            raise HTTPException(status_code=http_status.HTTP_404_NOT_FOUND, detail="Could not retrieve account!")

        return account

    async def transfer(self, transfer_request: TransferRequest) -> list[Account]:
        if transfer_request.from_account_id == transfer_request.to_account_id:
            raise HTTPException(
                status_code=http_status.HTTP_400_BAD_REQUEST, detail="Cannot transfer to the same account!"
            )

        source = await self.lock(account_id=transfer_request.from_account_id)
        destination = await self.lock(account_id=transfer_request.to_account_id)

        if source.balance < transfer_request.amount:
            raise HTTPException(status_code=http_status.HTTP_400_BAD_REQUEST, detail="Insufficient funds!")

        source.balance -= transfer_request.amount
        destination.balance += transfer_request.amount

        self.session.add(source)
        self.session.add(destination)
        await self.session.commit()
        await self.session.refresh(source)
        await self.session.refresh(destination)
        return [source, destination]
