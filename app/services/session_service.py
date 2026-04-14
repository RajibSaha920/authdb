#RedisSessionManager (create/get/delete)
import json
import uuid
from typing import Optional
import redis.asyncio as aioredis
from app.core.config import settings
 
 
class RedisSessionManager:
    """
    Manages server-side sessions in Redis.
    Session data is stored as JSON under the key  session:{session_id}
    """
 
    def __init__(self, redis_url: str = settings.REDIS_URL):
        self._redis_url = redis_url
        self._client: Optional[aioredis.Redis] = None
 
    async def connect(self):
        self._client = aioredis.from_url(self._redis_url, decode_responses=True)
 
    async def disconnect(self):
        if self._client:
            await self._client.aclose()
 
    @property
    def client(self) -> aioredis.Redis:
        if not self._client:
            raise RuntimeError("Redis not connected. Call connect() first.")
        return self._client
 
    async def create_session(self, data: dict, expiry: int = settings.SESSION_EXPIRY) -> str:
        """Store session data and return a new session_id."""
        session_id = str(uuid.uuid4())
        await self.client.setex(
            f"session:{session_id}",
            expiry,
            json.dumps(data),
        )
        return session_id
 
    async def get_session(self, session_id: str) -> Optional[dict]:
        """Return session data dict, or None if not found / expired."""
        raw = await self.client.get(f"session:{session_id}")
        return json.loads(raw) if raw else None
 
    async def update_session(self, session_id: str, data: dict, expiry: int = settings.SESSION_EXPIRY):
        """Overwrite session data and reset TTL."""
        await self.client.setex(f"session:{session_id}", expiry, json.dumps(data))
 
    async def delete_session(self, session_id: str):
        """Delete a session (logout)."""
        await self.client.delete(f"session:{session_id}")
 
    async def extend_session(self, session_id: str, expiry: int = settings.SESSION_EXPIRY):
        """Reset TTL without changing data (sliding expiry)."""
        await self.client.expire(f"session:{session_id}", expiry)
 
 
# Singleton used across the app
session_manager = RedisSessionManager()