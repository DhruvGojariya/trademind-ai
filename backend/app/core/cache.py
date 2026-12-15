"""Redis cache abstraction with automatic in-memory fallback for local dev."""

import json
import time
from typing import Any, Dict, Optional, Tuple

from app.core.config import settings
from app.core.logging import get_logger

logger = get_logger(__name__)


class CacheBackend:
    def __init__(self) -> None:
        self._memory: Dict[str, Tuple[Any, Optional[float]]] = {}
        self._redis = None
        if not settings.USE_IN_MEMORY_CACHE:
            try:
                import redis

                client = redis.from_url(settings.REDIS_URL, decode_responses=True)
                client.ping()
                self._redis = client
                logger.info("cache.redis_connected")
            except Exception as exc:
                logger.warning("cache.redis_unavailable_fallback_memory", error=str(exc))

    def get(self, key: str) -> Optional[Any]:
        if self._redis is not None:
            raw = self._redis.get(key)
            return json.loads(raw) if raw is not None else None
        entry = self._memory.get(key)
        if not entry:
            return None
        val, expires_at = entry
        if expires_at is not None and time.time() > expires_at:
            self._memory.pop(key, None)
            return None
        return val

    def set(self, key: str, value: Any, ttl_seconds: int = 60) -> None:
        if self._redis is not None:
            self._redis.setex(key, ttl_seconds, json.dumps(value, default=str))
            return
        expires_at = time.time() + ttl_seconds if ttl_seconds > 0 else None
        self._memory[key] = (value, expires_at)

    def delete(self, key: str) -> None:
        if self._redis is not None:
            self._redis.delete(key)
            return
        self._memory.pop(key, None)

    def health(self) -> Dict[str, Any]:
        if self._redis is not None:
            try:
                self._redis.ping()
                return {"backend": "redis", "status": "healthy"}
            except Exception as exc:
                return {"backend": "redis", "status": "degraded", "error": str(exc)}
        return {"backend": "in_memory", "status": "healthy", "keys": len(self._memory)}


cache = CacheBackend()
