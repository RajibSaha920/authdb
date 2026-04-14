#app entry point, Redis lifespan

from contextlib import asynccontextmanager
from fastapi import FastAPI
from app.core.config import settings
from app.api.routes.auth import router as auth_router
from app.services.session_service import session_manager
 
 
@asynccontextmanager
async def lifespan(app: FastAPI):
    # Startup: connect to Redis
    await session_manager.connect()
    yield
    # Shutdown: close Redis connection
    await session_manager.disconnect()
 
 
app = FastAPI(
    title=settings.APP_NAME,
    debug=settings.DEBUG,
    lifespan=lifespan,
)
 
app.include_router(auth_router, prefix="/api/v1")
 
 
@app.get("/health")
async def health():
    return {"status": "ok"}