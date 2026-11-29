import uuid
from datetime import datetime

from sqlmodel import Field

from app.schemas.account import AccountBase
from app.utils import generate_utc_time


class Account(AccountBase, table=True):
    __tablename__ = "account"

    account_id: uuid.UUID = Field(default_factory=uuid.uuid4, primary_key=True, index=True, nullable=False)
    created: datetime = Field(default_factory=generate_utc_time, nullable=False)
