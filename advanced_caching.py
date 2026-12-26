# Advanced Caching Module
# Provides flexible caching utilities

import logging
from typing import Any, Optional
from functools import wraps
import time

logger = logging.getLogger(__name__)


class Cache:
    """Simple in-memory cache"""
    
    def __init__(self, default_ttl: int = 300):
        self._store = {}
        self.default_ttl = default_ttl
    
    def get(self, key: str) -> Optional[Any]:
        """Get value from cache"""
        if key in self._store:
            entry = self._store[key]
            if time.time() < entry["expires"]:
                return entry["value"]
            del self._store[key]
        return None
    
    def set(self, key: str, value: Any, ttl: Optional[int] = None):
        """Set value in cache"""
        self._store[key] = {
            "value": value,
            "expires": time.time() + (self.default_ttl if ttl is None else ttl)
        }
    
    def delete(self, key: str):
        """Delete key from cache"""
        if key in self._store:
            del self._store[key]
    
    def clear(self):
        """Clear all cache entries"""
        self._store.clear()


class CacheFactory:
    """Factory for creating named caches"""
    
    def __init__(self):
        self._caches = {}
    
    def get_cache(self, name: str, ttl: int = 300) -> Cache:
        """Get or create a named cache"""
        if name not in self._caches:
            self._caches[name] = Cache(default_ttl=ttl)
        return self._caches[name]
    
    def clear_all(self):
        """Clear all caches"""
        for cache in self._caches.values():
            cache.clear()


def cached(cache_name: str = "default", ttl: int = 60):
    """Decorator to cache function results"""
    def decorator(func):
        cache = cache_factory.get_cache(cache_name, ttl)
        
        @wraps(func)
        def wrapper(*args, **kwargs):
            key = f"{func.__name__}:{str(args)}:{str(kwargs)}"
            result = cache.get(key)
            if result is None:
                result = func(*args, **kwargs)
                cache.set(key, result, ttl)
            return result
        return wrapper
    return decorator


# Module-level instance
cache_factory = CacheFactory()
