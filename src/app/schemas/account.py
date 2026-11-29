import uuid

from sqlmodel import Field, SQLModel


class AccountBase(SQLModel):
    owner_name: str = Field(index=True, nullable=False)
    balance: int = Field(default=0, ge=0, nullable=False)


class TransferRequest(SQLModel):
    from_account_id: uuid.UUID
    to_account_id: uuid.UUID
    amount: int = Field(gt=0)
