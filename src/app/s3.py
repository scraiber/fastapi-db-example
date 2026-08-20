import asyncio
import io
from contextlib import AsyncExitStack
from typing import Any

import aioboto3
from botocore.exceptions import ClientError
from fastapi import HTTPException
from fastapi import status as http_status

from app.config import settings

# aioboto3 clients are async context managers, so the process keeps one open for
# its whole lifetime instead of paying the handshake per request.
_stack = AsyncExitStack()
_client: Any = None
_lock = asyncio.Lock()


async def s3_client() -> Any:
    global _client
    if _client is not None:
        return _client

    async with _lock:
        if _client is None:
            session = aioboto3.Session()
            client = session.client(
                "s3",
                endpoint_url=settings.s3_endpoint_url,
                aws_access_key_id=settings.s3_access_key_id,
                aws_secret_access_key=settings.s3_secret_access_key_id,
                region_name=settings.s3_region_name,
            )
            _client = await _stack.enter_async_context(client)
    return _client


async def dispose_s3() -> None:
    global _client
    await _stack.aclose()
    _client = None


async def upload_to_s3(file: bytes, key: str) -> None:
    client = await s3_client()
    try:
        await client.upload_fileobj(io.BytesIO(file), settings.s3_bucket_name, key)
    except ClientError as ex:
        raise HTTPException(
            status_code=http_status.HTTP_500_INTERNAL_SERVER_ERROR,
            detail="File could not be uploaded",
        ) from ex


async def get_from_s3(key: str) -> bytes:
    client = await s3_client()
    try:
        obj = await client.get_object(Bucket=settings.s3_bucket_name, Key=key)
        return await obj["Body"].read()
    except ClientError as ex:
        if ex.response["Error"]["Code"] in {"NoSuchKey", "404"}:
            return b""
        raise HTTPException(
            status_code=http_status.HTTP_500_INTERNAL_SERVER_ERROR,
            detail="File could not be obtained",
        ) from ex


async def delete_from_bucket(key: str) -> None:
    client = await s3_client()
    try:
        await client.delete_object(Bucket=settings.s3_bucket_name, Key=key)
    except ClientError as ex:
        raise HTTPException(
            status_code=http_status.HTTP_500_INTERNAL_SERVER_ERROR,
            detail="File could not be deleted",
        ) from ex
