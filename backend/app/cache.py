"""Dual-Redis cache & distributed lock wrapper with graceful in-memory fallback."""
from __future__ import annotations

import json
import threading
import time
from typing import Any

try:
    import redis  # type: ignore
except ImportError:
    redis = None  # type: ignore

from app.config import settings


class CacheService:
    """Provides dashboard caching and distributed locks across Redis or local memory."""

    def __init__(self) -> None:
        self._mem_cache: dict[str, tuple[float, str]] = {}
        self._mem_locks: dict[str, float] = {}
        self._lock = threading.Lock()
        self._redis_cache: Any = None
        self._redis_core: Any = None
        self._redis_available = False
        self._try_connect()

    def _try_connect(self) -> None:
        if redis is None:
            return
        try:
            rc = redis.from_url(settings.REDIS_CACHE_URL, socket_connect_timeout=0.5, decode_responses=True)
            rc.ping()
            ro = redis.from_url(settings.REDIS_CORE_URL, socket_connect_timeout=0.5, decode_responses=True)
            ro.ping()
            self._redis_cache = rc
            self._redis_core = ro
            self._redis_available = True
        except Exception:
            self._redis_available = False

    @property
    def backend_mode(self) -> str:
        return "redis" if self._redis_available else "memory-fallback"

    def get_json(self, key: str) -> Any | None:
        if self._redis_available and self._redis_cache is not None:
            try:
                raw = self._redis_cache.get(key)
                return json.loads(raw) if raw else None
            except Exception:
                pass
        with self._lock:
            item = self._mem_cache.get(key)
            if not item:
                return None
            exp, raw = item
            if exp < time.time():
                self._mem_cache.pop(key, None)
                return None
            return json.loads(raw)

    def set_json(self, key: str, value: Any, ttl_seconds: int = 120) -> None:
        payload = json.dumps(value, default=str)
        if self._redis_available and self._redis_cache is not None:
            try:
                self._redis_cache.setex(key, ttl_seconds, payload)
                return
            except Exception:
                pass
        with self._lock:
            self._mem_cache[key] = (time.time() + ttl_seconds, payload)

    def invalidate_prefix(self, prefix: str) -> None:
        if self._redis_available and self._redis_cache is not None:
            try:
                for k in self._redis_cache.scan_iter(match=f"{prefix}*"):
                    self._redis_cache.delete(k)
            except Exception:
                pass
        with self._lock:
            for k in [k for k in self._mem_cache if k.startswith(prefix)]:
                self._mem_cache.pop(k, None)

    def acquire_lock(self, key: str, ttl_seconds: int = 30) -> bool:
        if self._redis_available and self._redis_core is not None:
            try:
                return bool(self._redis_core.set(key, "1", nx=True, ex=ttl_seconds))
            except Exception:
                pass
        now = time.time()
        with self._lock:
            exp = self._mem_locks.get(key, 0.0)
            if exp > now:
                return False
            self._mem_locks[key] = now + ttl_seconds
            return True

    def release_lock(self, key: str) -> None:
        if self._redis_available and self._redis_core is not None:
            try:
                self._redis_core.delete(key)
                return
            except Exception:
                pass
        with self._lock:
            self._mem_locks.pop(key, None)


cache_service = CacheService()
