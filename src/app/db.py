from collections.abc import AsyncIterator

from sqlalchemy.ext.asyncio import async_sessionmaker, create_async_engine
from sqlmodel import SQLModel
from sqlmodel.ext.asyncio.session import AsyncSession

from app.config import settings

# Writes go to the primary, reads to the streaming replica.
primary_engine = create_async_engine(settings.primary_database_url, echo=False, pool_pre_ping=True)
primary_async_session = async_sessionmaker(primary_engine, class_=AsyncSession, expire_on_commit=False)

replica_engine = create_async_engine(settings.replica_database_url, echo=False, pool_pre_ping=True)
replica_async_session = async_sessionmaker(replica_engine, class_=AsyncSession, expire_on_commit=False)


async def get_primary_session() -> AsyncIterator[AsyncSession]:
    async with primary_async_session() as session:
        yield session


async def get_replica_session() -> AsyncIterator[AsyncSession]:
    async with replica_async_session() as session:
        yield session


async def init_db() -> None:
    async with primary_engine.begin() as conn:
        await conn.run_sync(SQLModel.metadata.create_all)


async def dispose_db() -> None:
    await primary_engine.dispose()
    await replica_engine.dispose()
