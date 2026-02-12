"""
Clear Redis cache to force fresh results
"""
import asyncio
from core.cache.redis_client import get_cache

async def clear_cache():
    redis = await get_cache()

    # Clear all keys with retrieval prefix
    await redis.clear_pattern("retrieval:*")

    # Also clear all keys to be safe
    if redis.client:
        await redis.client.flushall()
        print("Flushed all Redis cache")
    else:
        print("Redis not available")

if __name__ == "__main__":
    asyncio.run(clear_cache())
