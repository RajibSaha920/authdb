#Pydantic request/response schemas

from datetime import datetime
from typing import Optional
from pydantic import BaseModel, EmailStr, field_validator
 
 
# ── Request schemas ──────────────────────────────────────────────────────────
 
class UserRegister(BaseModel):
    email: EmailStr
    username: str
    password: str
 
    @field_validator("password")
    @classmethod
    def password_strength(cls, v: str) -> str:
        if len(v) < 8:
            raise ValueError("Password must be at least 8 characters")
        return v
 
    @field_validator("username")
    @classmethod
    def username_valid(cls, v: str) -> str:
        if len(v) < 3:
            raise ValueError("Username must be at least 3 characters")
        return v.lower()
 
 
class UserLogin(BaseModel):
    email: EmailStr
    password: str
 
 
class RefreshTokenRequest(BaseModel):
    refresh_token: str
 
 
# ── Response schemas ─────────────────────────────────────────────────────────
 
class UserOut(BaseModel):
    id: int
    email: str
    username: str
    is_active: bool
    created_at: datetime
 
    model_config = {"from_attributes": True}
 
 
class TokenResponse(BaseModel):
    access_token: str
    refresh_token: str
    token_type: str = "bearer"
    session_id: str
 
 
class MessageResponse(BaseModel):
    message: str