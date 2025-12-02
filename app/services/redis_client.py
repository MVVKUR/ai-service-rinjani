"""Redis client for caching and job storage"""

import json
import logging
from typing import Optional, Any, Dict, List
from datetime import timedelta

import redis.asyncio as redis

from ..core.config import settings

logger = logging.getLogger(__name__)


class RedisClient:
    """Async Redis client wrapper"""

    def __init__(self):
        self._client: Optional[redis.Redis] = None
        self._connected = False

    async def connect(self) -> None:
        """Connect to Redis"""
        if self._client is None:
            try:
                self._client = redis.from_url(
                    settings.redis_url,
                    encoding="utf-8",
                    decode_responses=True,
                )
                # Test connection
                await self._client.ping()
                self._connected = True
                logger.info(f"Connected to Redis at {settings.redis_host}:{settings.redis_port}")
            except Exception as e:
                logger.error(f"Failed to connect to Redis: {e}")
                self._connected = False
                raise

    async def disconnect(self) -> None:
        """Disconnect from Redis"""
        if self._client:
            await self._client.close()
            self._client = None
            self._connected = False
            logger.info("Disconnected from Redis")

    async def health_check(self) -> bool:
        """Check Redis connection health"""
        try:
            if self._client is None:
                await self.connect()
            await self._client.ping()
            return True
        except Exception as e:
            logger.error(f"Redis health check failed: {e}")
            return False

    async def _ensure_connected(self) -> None:
        """Ensure Redis is connected"""
        if self._client is None or not self._connected:
            await self.connect()

    # Basic operations
    async def get(self, key: str) -> Optional[str]:
        """Get a value by key"""
        await self._ensure_connected()
        return await self._client.get(key)

    async def set(
        self,
        key: str,
        value: str,
        ttl_seconds: Optional[int] = None
    ) -> bool:
        """Set a value with optional TTL"""
        await self._ensure_connected()
        if ttl_seconds:
            return await self._client.setex(key, ttl_seconds, value)
        return await self._client.set(key, value)

    async def delete(self, key: str) -> bool:
        """Delete a key"""
        await self._ensure_connected()
        return await self._client.delete(key) > 0

    async def exists(self, key: str) -> bool:
        """Check if key exists"""
        await self._ensure_connected()
        return await self._client.exists(key) > 0

    # JSON operations
    async def get_json(self, key: str) -> Optional[Dict[str, Any]]:
        """Get and parse JSON value"""
        value = await self.get(key)
        if value:
            try:
                return json.loads(value)
            except json.JSONDecodeError:
                logger.error(f"Failed to parse JSON for key: {key}")
                return None
        return None

    async def set_json(
        self,
        key: str,
        value: Dict[str, Any],
        ttl_seconds: Optional[int] = None
    ) -> bool:
        """Serialize and set JSON value"""
        json_str = json.dumps(value, default=str)
        return await self.set(key, json_str, ttl_seconds)

    # List operations
    async def lpush(self, key: str, *values: str) -> int:
        """Push values to list head"""
        await self._ensure_connected()
        return await self._client.lpush(key, *values)

    async def rpush(self, key: str, *values: str) -> int:
        """Push values to list tail"""
        await self._ensure_connected()
        return await self._client.rpush(key, *values)

    async def lrange(self, key: str, start: int, end: int) -> List[str]:
        """Get range of list values"""
        await self._ensure_connected()
        return await self._client.lrange(key, start, end)

    async def llen(self, key: str) -> int:
        """Get list length"""
        await self._ensure_connected()
        return await self._client.llen(key)

    # Hash operations
    async def hget(self, name: str, key: str) -> Optional[str]:
        """Get hash field value"""
        await self._ensure_connected()
        return await self._client.hget(name, key)

    async def hset(self, name: str, key: str, value: str) -> int:
        """Set hash field value"""
        await self._ensure_connected()
        return await self._client.hset(name, key, value)

    async def hgetall(self, name: str) -> Dict[str, str]:
        """Get all hash fields"""
        await self._ensure_connected()
        return await self._client.hgetall(name)

    async def hdel(self, name: str, *keys: str) -> int:
        """Delete hash fields"""
        await self._ensure_connected()
        return await self._client.hdel(name, *keys)

    # Key scanning
    async def scan_keys(self, pattern: str, count: int = 100) -> List[str]:
        """Scan for keys matching pattern"""
        await self._ensure_connected()
        keys = []
        cursor = 0
        while True:
            cursor, batch = await self._client.scan(cursor, match=pattern, count=count)
            keys.extend(batch)
            if cursor == 0:
                break
        return keys

    # TTL operations
    async def expire(self, key: str, seconds: int) -> bool:
        """Set key expiration"""
        await self._ensure_connected()
        return await self._client.expire(key, seconds)

    async def ttl(self, key: str) -> int:
        """Get key TTL in seconds"""
        await self._ensure_connected()
        return await self._client.ttl(key)


# Global instance
redis_client = RedisClient()
