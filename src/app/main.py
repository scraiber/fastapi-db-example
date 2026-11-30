from collections.abc import AsyncIterator
from contextlib import asynccontextmanager

from fastapi import FastAPI
from fastapi.middleware.cors import CORSMiddleware

from app.cache import dispose_redis
from app.config import settings
from app.db import dispose_db, init_db
from app.router import account, health, quota, redis, s3, user
from app.s3 import dispose_s3


@asynccontextmanager
async def lifespan(app: FastAPI) -> AsyncIterator[None]:
    # We create the tables in the database if they don't exist
    await init_db()
    yield
    await dispose_redis()
    await dispose_s3()
    await dispose_db()


app = FastAPI(
    title="FastAPI example API for DB operations",
    description="This is the specification of the API for working with FastAPI and common databases",
    version="1.0.0",
    lifespan=lifespan,
)

app.add_middleware(
    CORSMiddleware,
    allow_origins=settings.cors_allow_origins,
    allow_credentials=True,
    allow_methods=["*"],
    allow_headers=["*"],
)

app.include_router(health.router, prefix="/health", tags=["health"])
app.include_router(user.router, prefix="/user", tags=["user (postgresql_example)"])
app.include_router(redis.router, prefix="/redis", tags=["redis"])
app.include_router(s3.router, prefix="/s3", tags=["s3"])
app.include_router(account.router, prefix="/account", tags=["account (postgresql_example)"])
app.include_router(quota.router, prefix="/quota", tags=["quota (postgresql_example)"])
