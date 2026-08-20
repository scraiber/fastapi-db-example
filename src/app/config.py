import os
from functools import lru_cache

from pydantic import Field
from pydantic_settings import BaseSettings, SettingsConfigDict


class Settings(BaseSettings):
    # VAULT_PATH lets a secret store mount the env file somewhere other than the repo root.
    model_config = SettingsConfigDict(env_file=os.environ.get("VAULT_PATH", ".env"), extra="ignore")

    primary_database_url: str
    replica_database_url: str

    redis_url: str
    redis_max_connections: int = 100

    s3_bucket_name: str
    s3_access_key_id: str
    s3_secret_access_key_id: str
    s3_endpoint_url: str | None = None
    s3_region_name: str = "us-east-1"

    # Explicit list, because "*" plus credentials is rejected by browsers.
    cors_allow_origins: list[str] = Field(default_factory=lambda: ["http://localhost:3000"])


@lru_cache
def get_settings() -> Settings:
    return Settings()  # type: ignore[call-arg]


settings = get_settings()
