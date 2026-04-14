#fixtures: SQLite, fakeredis, client

import pytest
import pytest_asyncio
from httpx import AsyncClient, ASGITransport
from sqlalchemy.ext.asyncio import create_async_engine, async_sessionmaker, AsyncSession
from unittest.mock import AsyncMock, MagicMock
import fakeredis.aioredis
 
from app.main import app
from app.db.session import Base, get_db
from app.services.session_service import session_manager
 
# ── In-memory SQLite for tests ───────────────────────────────────────────────
TEST_DATABASE_URL = "sqlite+aiosqlite:///:memory:"
 
test_engine = create_async_engine(TEST_DATABASE_URL, echo=False)
TestSession = async_sessionmaker(bind=test_engine, expire_on_commit=False)
 
 
@pytest_asyncio.fixture(scope="function", autouse=True)
async def setup_db():
    """Create all tables before each test, drop after."""
    async with test_engine.begin() as conn:
        await conn.run_sync(Base.metadata.create_all)
    yield
    async with test_engine.begin() as conn:
        await conn.run_sync(Base.metadata.drop_all)
 
 
@pytest_asyncio.fixture
async def db_session() -> AsyncSession:
    async with TestSession() as session:
        yield session
 
 
@pytest_asyncio.fixture
async def fake_redis():
    """In-memory fakeredis instance — no real Redis required."""
    redis = fakeredis.aioredis.FakeRedis(decode_responses=True)
    original_client = session_manager._client
    session_manager._client = redis
    yield redis
    session_manager._client = original_client
    await redis.aclose()
 
 
@pytest_asyncio.fixture
async def client(db_session, fake_redis) -> AsyncClient:
    """AsyncClient wired to the test DB and fake Redis."""
    async def override_get_db():
        yield db_session
 
    app.dependency_overrides[get_db] = override_get_db
 
    async with AsyncClient(
        transport=ASGITransport(app=app),
        base_url="http://test",
    ) as ac:
        yield ac
 
    app.dependency_overrides.clear()
 
 
# ── Reusable helpers ─────────────────────────────────────────────────────────
 
@pytest_asyncio.fixture
async def registered_user(client: AsyncClient) -> dict:
    """Register a user and return the payload."""
    payload = {"email": "test@example.com", "username": "testuser", "password": "secret123"}
    resp = await client.post("/api/v1/auth/register", json=payload)
    assert resp.status_code == 201
    return payload
 
 
@pytest_asyncio.fixture
async def auth_headers(client: AsyncClient, registered_user: dict) -> dict:
    """Log in and return Authorization headers with a valid access token."""
    resp = await client.post("/api/v1/auth/login", json={
        "email": registered_user["email"],
        "password": registered_user["password"],
    })
    assert resp.status_code == 200
    token = resp.json()["access_token"]
    return {"Authorization": f"Bearer {token}"}