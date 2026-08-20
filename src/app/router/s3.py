from fastapi import APIRouter, HTTPException
from fastapi import status as http_status

from app.s3 import delete_from_bucket, get_from_s3, upload_to_s3

router = APIRouter()


@router.post("/", status_code=201)
async def create_s3_item(key: str, value: str) -> None:
    await upload_to_s3(file=value.encode("utf-8"), key=key)


@router.get("/", status_code=200, response_model=str)
async def get_s3_item(key: str) -> str:
    out = await get_from_s3(key=key)
    if out == b"":
        raise HTTPException(status_code=http_status.HTTP_404_NOT_FOUND, detail="Could not retrieve item!")
    return out.decode("utf-8")


@router.put("/", status_code=200)
async def update_s3_item(key: str, value: str) -> None:
    await upload_to_s3(file=value.encode("utf-8"), key=key)


@router.delete("/", status_code=200)
async def delete_s3_item(key: str) -> None:
    await delete_from_bucket(key=key)
