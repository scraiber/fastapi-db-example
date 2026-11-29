from sqlmodel import Field, SQLModel


class QuotaBase(SQLModel):
    name: str = Field(index=True, nullable=False)
    max_count: int = Field(gt=0, nullable=False)
