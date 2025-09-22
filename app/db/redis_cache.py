from __future__ import annotations

from typing import Optional

import redis.asyncio as redis

from app.config import get_settings

_settings = get_settings()


async def get_redis_client() -> redis.Redis:
    kwargs = {
        "decode_responses": True,
        "encoding_errors": "replace",
    }
    if _settings.redis_username:
        kwargs["username"] = _settings.redis_username
    if _settings.redis_password:
        kwargs["password"] = _settings.redis_password
    return redis.from_url(_settings.redis_url, **kwargs)


async def set_status(redis_client: redis.Redis, key: str, value: str, ttl: int = 3600) -> None:
    await redis_client.set(name=key, value=value, ex=ttl)


async def get_status(redis_client: redis.Redis, key: str) -> Optional[str]:
    return await redis_client.get(name=key)
