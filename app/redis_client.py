import redis.asyncio as redis
import logging
from typing import Optional

from .config import settings

logger = logging.getLogger(__name__)


class RedisClient:
    """Async Redis client for job storage and caching"""

    def __init__(self):
        self.client: Optional[redis.Redis] = None

    async def connect(self):
        """Connect to Redis"""
        try:
            self.client = redis.from_url(
                settings.redis_url,
                encoding="utf-8",
                decode_responses=True,
            )
            # Test connection
            await self.client.ping()
            logger.info(f"Connected to Redis at {settings.redis_host}:{settings.redis_port}")
        except Exception as e:
            logger.error(f"Failed to connect to Redis: {e}", exc_info=True)
            raise

    async def disconnect(self):
        """Disconnect from Redis"""
        if self.client:
            await self.client.close()
            logger.info("Disconnected from Redis")

    async def get(self, key: str) -> Optional[str]:
        """Get value from Redis"""
        if not self.client:
            await self.connect()
        return await self.client.get(key)

    async def set(self, key: str, value: str, ex: Optional[int] = None):
        """Set value in Redis with optional expiration"""
        if not self.client:
            await self.connect()
        await self.client.set(key, value, ex=ex)

    async def delete(self, key: str):
        """Delete key from Redis"""
        if not self.client:
            await self.connect()
        await self.client.delete(key)

    async def exists(self, key: str) -> bool:
        """Check if key exists in Redis"""
        if not self.client:
            await self.connect()
        return await self.client.exists(key) > 0


# Singleton instance
redis_client = RedisClient()
