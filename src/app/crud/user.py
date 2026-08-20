import uuid

from fastapi import HTTPException
from fastapi import status as http_status
from sqlmodel import select
from sqlmodel.ext.asyncio.session import AsyncSession

from app.models.user import User
from app.schemas.user import UserBase, UserNames


class UserCRUD:
    def __init__(self, session: AsyncSession):
        self.session = session

    async def create(self, user_names: UserNames) -> User:
        user = User.model_validate(user_names)
        self.session.add(user)
        await self.session.commit()
        await self.session.refresh(user)
        return user

    async def find(self, user_id: uuid.UUID) -> User | None:
        result = await self.session.exec(select(User).where(User.user_id == user_id))
        return result.one_or_none()

    async def get(self, user_id: uuid.UUID) -> User:
        user = await self.find(user_id=user_id)

        if user is None:
            raise HTTPException(status_code=http_status.HTTP_404_NOT_FOUND, detail="Could not retrieve user!")

        return user

    async def get_all(self) -> list[User]:
        result = await self.session.exec(select(User))
        return list(result.all())

    async def update_user(self, user_id: uuid.UUID, user_base: UserBase) -> User:
        user = await self.get(user_id=user_id)

        for key, value in user_base.model_dump(exclude_unset=True).items():
            setattr(user, key, value)

        self.session.add(user)
        await self.session.commit()
        await self.session.refresh(user)
        return user

    async def delete_user(self, user_id: uuid.UUID) -> User:
        user = await self.get(user_id=user_id)

        await self.session.delete(user)
        await self.session.commit()
        return user
