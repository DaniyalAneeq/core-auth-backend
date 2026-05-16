from redis.asyncio import Redis

from app.core.config import settings


_redis_client: Redis | None = None


async def get_redis_client() -> Redis:
    """Return the shared async Redis client, creating it when needed."""
    global _redis_client

    if _redis_client is None:
        _redis_client = Redis.from_url(settings.REDIS_URL, decode_responses=True)

    return _redis_client


async def close_redis_client() -> None:
    """Close the shared async Redis client if it exists."""
    global _redis_client

    if _redis_client is not None:
        await _redis_client.aclose()
        _redis_client = None


def _get_blacklist_key(jti: str) -> str:
    return f"token_blacklist:{jti}"


async def blacklist_token(jti: str, ttl_seconds: int) -> None:
    """Store a token jti in the blacklist for the provided TTL."""
    if ttl_seconds <= 0:
        return

    redis_client = await get_redis_client()
    await redis_client.set(_get_blacklist_key(jti), "1", ex=ttl_seconds)


async def is_token_blacklisted(jti: str) -> bool:
    """Return whether a token jti exists in the blacklist."""
    redis_client = await get_redis_client()
    return bool(await redis_client.exists(_get_blacklist_key(jti)))
