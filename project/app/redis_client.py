from redis import Redis

from app.config import get_settings

_client: Redis | None = None


def init_redis() -> None:
    global _client
    _client = Redis.from_url(get_settings().redis_url, decode_responses=True)
    _client.ping()


def close_redis() -> None:
    global _client
    if _client is not None:
        _client.close()
        _client = None


def get_redis() -> Redis:
    if _client is None:
        raise RuntimeError("Redis client is not initialised")
    return _client
