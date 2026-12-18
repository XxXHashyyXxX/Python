from functools import lru_cache

from pydantic_settings import BaseSettings, SettingsConfigDict


class Settings(BaseSettings):
    model_config = SettingsConfigDict(env_file=".env", extra="ignore")

    database_url: str = "postgresql://postgres:postgres@localhost:5432/chatterd"
    db_pool_min: int = 1
    db_pool_max: int = 10

    redis_url: str = "redis://localhost:6379/0"

    jwt_secret: str = "dev-only-secret-set-JWT_SECRET-in-your-.env-file"
    jwt_algorithm: str = "HS256"
    access_token_ttl_minutes: int = 15
    refresh_token_ttl_days: int = 7


@lru_cache
def get_settings() -> Settings:
    return Settings()
