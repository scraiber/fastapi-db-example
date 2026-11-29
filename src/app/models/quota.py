import uuid
from datetime import datetime

from sqlmodel import Field

from app.schemas.quota import QuotaBase
from app.utils import generate_utc_time


class Quota(QuotaBase, table=True):
    __tablename__ = "quota"

    quota_id: uuid.UUID = Field(default_factory=uuid.uuid4, primary_key=True, index=True, nullable=False)
    count: int = Field(default=0, nullable=False)
    created: datetime = Field(default_factory=generate_utc_time, nullable=False)
