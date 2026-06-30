import redis.asyncio as aioredis
from app.core.config import settings

_redis: aioredis.Redis | None = None


async def get_redis() -> aioredis.Redis:
    global _redis
    if _redis is None:
        _redis = aioredis.from_url(settings.redis_url(0), decode_responses=True)
    return _redis


async def close_redis():
    global _redis
    if _redis:
        await _redis.aclose()
        _redis = None


class RateLimitCache:
    def __init__(self, redis: aioredis.Redis):
        self.redis = redis

    async def increment(self, key: str, window: int = 60) -> int:
        pipe = self.redis.pipeline()
        pipe.incr(key)
        pipe.expire(key, window)
        results = await pipe.execute()
        return results[0]

    async def get(self, key: str) -> int:
        val = await self.redis.get(key)
        return int(val) if val else 0


class TokenBlacklist:
    PREFIX = "blacklist:"

    def __init__(self, redis: aioredis.Redis):
        self.redis = redis

    async def add(self, jti: str, expire_seconds: int) -> None:
        await self.redis.setex(f"{self.PREFIX}{jti}", expire_seconds, "1")

    async def is_blacklisted(self, jti: str) -> bool:
        return bool(await self.redis.exists(f"{self.PREFIX}{jti}"))


class LoginAttemptTracker:
    PREFIX = "login_attempts:"
    LOCK_PREFIX = "account_lock:"

    def __init__(self, redis: aioredis.Redis):
        self.redis = redis

    async def increment(self, identifier: str) -> int:
        key = f"{self.PREFIX}{identifier}"
        count = await self.redis.incr(key)
        if count == 1:
            await self.redis.expire(key, 900)  # 15 min window
        return count

    async def reset(self, identifier: str) -> None:
        await self.redis.delete(f"{self.PREFIX}{identifier}")

    async def get_count(self, identifier: str) -> int:
        val = await self.redis.get(f"{self.PREFIX}{identifier}")
        return int(val) if val else 0

    async def lock(self, identifier: str, minutes: int) -> None:
        await self.redis.setex(f"{self.LOCK_PREFIX}{identifier}", minutes * 60, "1")

    async def is_locked(self, identifier: str) -> bool:
        return bool(await self.redis.exists(f"{self.LOCK_PREFIX}{identifier}"))
