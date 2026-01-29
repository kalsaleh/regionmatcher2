"""In-memory cache service for analysis results."""
import logging
from typing import Optional, Any, Dict


class CacheService:
    """Service for caching analysis results in memory."""

    def __init__(self):
        self._cache: Dict[tuple, Any] = {}

    def get(self, key: tuple) -> Optional[Any]:
        """Get an item from cache."""
        return self._cache.get(key)

    def set(self, key: tuple, value: Any) -> None:
        """Set an item in cache."""
        self._cache[key] = value

    def has(self, key: tuple) -> bool:
        """Check if key exists in cache."""
        return key in self._cache

    def clear(self) -> int:
        """Clear all cache entries and return count of cleared items."""
        count = len(self._cache)
        self._cache.clear()
        return count

    def stats(self) -> Dict[str, int]:
        """Get cache statistics."""
        return {
            "cached_entries": len(self._cache),
            "message": f"Cache contains {len(self._cache)} analyzed companies"
        }

    @staticmethod
    def create_key(
        name: str,
        url: Optional[str],
        methods: list,
        mode_or_depth: str
    ) -> tuple:
        """Create a cache key from analysis parameters."""
        method_key = '_'.join(sorted(methods))
        return (
            name.lower(),
            url.lower() if url else '',
            method_key,
            mode_or_depth
        )


# Global cache instance
cache = CacheService()
