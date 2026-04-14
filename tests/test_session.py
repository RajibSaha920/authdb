# unit tests for Redis session CRUD

import pytest
import pytest_asyncio
import fakeredis.aioredis
from app.services.session_service import RedisSessionManager
 
 
@pytest_asyncio.fixture
async def mgr():
    redis = fakeredis.aioredis.FakeRedis(decode_responses=True)
    m = RedisSessionManager()
    m._client = redis
    yield m
    await redis.aclose()
 
 
@pytest.mark.asyncio
async def test_create_and_get_session(mgr):
    sid = await mgr.create_session({"user_id": 1, "username": "alice"})
    data = await mgr.get_session(sid)
    assert data["user_id"] == 1
    assert data["username"] == "alice"
 
 
@pytest.mark.asyncio
async def test_get_nonexistent_session_returns_none(mgr):
    result = await mgr.get_session("doesnotexist")
    assert result is None
 
 
@pytest.mark.asyncio
async def test_delete_session(mgr):
    sid = await mgr.create_session({"user_id": 2})
    await mgr.delete_session(sid)
    assert await mgr.get_session(sid) is None
 
 
@pytest.mark.asyncio
async def test_update_session(mgr):
    sid = await mgr.create_session({"user_id": 3, "role": "user"})
    await mgr.update_session(sid, {"user_id": 3, "role": "admin"})
    data = await mgr.get_session(sid)
    assert data["role"] == "admin"
 
 
@pytest.mark.asyncio
async def test_extend_session_keeps_data(mgr):
    sid = await mgr.create_session({"user_id": 4})
    await mgr.extend_session(sid, expiry=7200)
    data = await mgr.get_session(sid)
    assert data["user_id"] == 4