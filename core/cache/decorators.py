"""
Caching decorators for performance optimization
"""
import hashlib
import functools
from typing import Callable, Any
from loguru import logger


def cache_key(*args, **kwargs) -> str:
    """Generate cache key from function arguments"""
    key_parts = []
    
    # Add positional args (skip self/cls)
    for arg in args[1:]:  # Skip first arg (self/cls)
        if isinstance(arg, (str, int, float, bool)):
            key_parts.append(str(arg))
        else:
            # For complex objects, use hash
            key_parts.append(str(hash(str(arg))))
    
    # Add keyword args
    for k, v in sorted(kwargs.items()):
        if isinstance(v, (str, int, float, bool)):
            key_parts.append(f"{k}:{v}")
    
    # Create hash
    key_str = ":".join(key_parts)
    return hashlib.md5(key_str.encode()).hexdigest()


def cached(ttl: int = 600, key_prefix: str = ""):
    """
    Decorator to cache async function results in Redis
    
    Args:
        ttl: Time to live in seconds (default 10 minutes)
        key_prefix: Prefix for cache keys
    """
    def decorator(func: Callable) -> Callable:
        @functools.wraps(func)
        async def wrapper(*args, **kwargs) -> Any:
            from core.cache import get_cache
            
            cache = await get_cache()
            
            # Generate cache key
            func_name = f"{func.__module__}.{func.__name__}"
            arg_key = cache_key(*args, **kwargs)
            full_key = f"{key_prefix}:{func_name}:{arg_key}" if key_prefix else f"{func_name}:{arg_key}"
            
            # Try to get from cache
            cached_result = await cache.get(full_key)
            if cached_result is not None:
                logger.debug(f"Cache HIT: {full_key[:50]}...")
                return cached_result
            
            # Cache miss - call function
            logger.debug(f"Cache MISS: {full_key[:50]}...")
            result = await func(*args, **kwargs)
            
            # Store in cache
            await cache.set(full_key, result, ttl=ttl)
            
            return result
        
        return wrapper
    return decorator
