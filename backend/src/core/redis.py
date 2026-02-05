"""
Redis Configuration and Client Management
Used for caching, sessions, and pub/sub.
"""

from typing import Optional
import redis.asyncio as redis
import structlog

from src.core.config import settings


logger = structlog.get_logger()

# Global Redis client
redis_client: Optional[redis.Redis] = None


async def init_redis() -> None:
    """Initialize Redis connection."""
    global redis_client
    logger.info("Initializing Redis connection", url=settings.REDIS_URL.split("@")[-1])
    redis_client = redis.from_url(
        settings.REDIS_URL,
        encoding="utf-8",
        decode_responses=True,
    )
    # Test connection
    await redis_client.ping()
    logger.info("Redis connection established")


async def close_redis() -> None:
    """Close Redis connection."""
    global redis_client
    if redis_client:
        logger.info("Closing Redis connection")
        await redis_client.close()
        redis_client = None
        logger.info("Redis connection closed")


def get_redis() -> redis.Redis:
    """Get Redis client instance."""
    if redis_client is None:
        raise RuntimeError("Redis client not initialized")
    return redis_client


class RedisCache:
    """Redis cache helper with common operations."""

    def __init__(self, prefix: str = "axobot"):
        self.prefix = prefix
        self.default_ttl = settings.REDIS_CACHE_TTL

    def _key(self, key: str) -> str:
        """Generate prefixed key."""
        return f"{self.prefix}:{key}"

    async def get(self, key: str) -> Optional[str]:
        """Get value from cache."""
        client = get_redis()
        return await client.get(self._key(key))

    async def set(
        self, key: str, value: str, ttl: Optional[int] = None
    ) -> None:
        """Set value in cache with optional TTL."""
        client = get_redis()
        await client.set(
            self._key(key),
            value,
            ex=ttl or self.default_ttl
        )

    async def delete(self, key: str) -> None:
        """Delete key from cache."""
        client = get_redis()
        await client.delete(self._key(key))

    async def exists(self, key: str) -> bool:
        """Check if key exists."""
        client = get_redis()
        return await client.exists(self._key(key)) > 0

    async def incr(self, key: str, ttl: Optional[int] = None) -> int:
        """Increment counter."""
        client = get_redis()
        pipe = client.pipeline()
        pipe.incr(self._key(key))
        if ttl:
            pipe.expire(self._key(key), ttl)
        results = await pipe.execute()
        return results[0]


# Session cache for widget sessions
session_cache = RedisCache(prefix="session")

# Conversation cache for recent messages
conversation_cache = RedisCache(prefix="conv")

# Semantic cache for LLM responses
semantic_cache = RedisCache(prefix="semantic")

# Rate limit cache
rate_limit_cache = RedisCache(prefix="ratelimit")
