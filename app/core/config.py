#settings via pydantic-settings

from pydantic_settings import BaseSettings
from typing import Optional
 
 
class Settings(BaseSettings):
    # App
    APP_NAME: str = "FastAPI Auth"
    DEBUG: bool = False
 
    # Database
    DATABASE_URL: str = "postgresql+asyncpg://user:password@localhost:5432/authdb"
    SYNC_DATABASE_URL: str = "postgresql+psycopg2://user:password@localhost:5432/authdb"
 
    # Redis
    REDIS_URL: str = "redis://localhost:6379"
    SESSION_EXPIRY: int = 3600  # 1 hour
 
    # JWT
    JWT_SECRET_KEY: str = "super-secret-jwt-key-change-in-production"
    JWT_ALGORITHM: str = "HS256"
    ACCESS_TOKEN_EXPIRE_MINUTES: int = 30
    REFRESH_TOKEN_EXPIRE_DAYS: int = 7
 
    class Config:
        env_file = ".env"
 
 
settings = Settings()
