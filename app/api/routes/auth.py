#/register /login /refresh /logout /me

from fastapi import APIRouter, Depends, HTTPException, Response, Cookie, status
from sqlalchemy.ext.asyncio import AsyncSession
from typing import Optional
 
from app.db.session import get_db
from app.schemas.auth import (
    UserRegister, UserLogin, RefreshTokenRequest,
    UserOut, TokenResponse, MessageResponse,
)
from app.services.user_service import (
    get_user_by_email, create_user, authenticate_user,
)
from app.services.session_service import session_manager
from app.core.jwt import create_access_token, create_refresh_token, verify_token_type
from app.api.deps import get_current_user_session, get_current_user_jwt
from app.models.user import User
 
router = APIRouter(prefix="/auth", tags=["auth"])
 
 
@router.post("/register", response_model=UserOut, status_code=status.HTTP_201_CREATED)
async def register(payload: UserRegister, db: AsyncSession = Depends(get_db)):
    """Register a new user."""
    if await get_user_by_email(db, payload.email):
        raise HTTPException(status_code=400, detail="Email already registered")
    user = await create_user(db, payload.email, payload.username, payload.password)
    return user
 
 
@router.post("/login", response_model=TokenResponse)
async def login(
    payload: UserLogin,
    response: Response,
    db: AsyncSession = Depends(get_db),
):
    """
    Authenticate a user and return:
    - JWT access token  (short-lived, for API calls)
    - JWT refresh token (long-lived, to get new access tokens)
    - Redis session_id  (stored as an HttpOnly cookie, for web clients)
    """
    user = await authenticate_user(db, payload.email, payload.password)
    if not user:
        raise HTTPException(status_code=401, detail="Invalid credentials")
 
    access_token = create_access_token(user.id)
    refresh_token = create_refresh_token(user.id)
 
    # Create server-side Redis session
    session_id = await session_manager.create_session({
        "user_id": user.id,
        "username": user.username,
        "email": user.email,
    })
 
    # Set HttpOnly session cookie (for browser clients)
    response.set_cookie(
        key="session_id",
        value=session_id,
        httponly=True,
        secure=True,       # set False in local dev without HTTPS
        samesite="lax",
        max_age=3600,
    )
 
    return TokenResponse(
        access_token=access_token,
        refresh_token=refresh_token,
        session_id=session_id,
    )
 
 
@router.post("/refresh", response_model=TokenResponse)
async def refresh_tokens(
    payload: RefreshTokenRequest,
    response: Response,
):
    """Use a valid refresh token to obtain a new access + refresh token pair."""
    user_id = verify_token_type(payload.refresh_token, "refresh")
    if not user_id:
        raise HTTPException(status_code=401, detail="Invalid or expired refresh token")
 
    new_access = create_access_token(user_id)
    new_refresh = create_refresh_token(user_id)
 
    # Issue a fresh Redis session alongside new tokens
    session_id = await session_manager.create_session({"user_id": user_id})
    response.set_cookie(key="session_id", value=session_id, httponly=True, secure=True, samesite="lax", max_age=3600)
 
    return TokenResponse(access_token=new_access, refresh_token=new_refresh, session_id=session_id)
 
 
@router.post("/logout", response_model=MessageResponse)
async def logout(
    response: Response,
    session_id: Optional[str] = Cookie(default=None),
    current_user: User = Depends(get_current_user_jwt),
):
    """Invalidate the server-side session and clear the cookie."""
    if session_id:
        await session_manager.delete_session(session_id)
    response.delete_cookie("session_id")
    return {"message": "Logged out successfully"}
 
 
@router.get("/me", response_model=UserOut)
async def get_me_jwt(current_user: User = Depends(get_current_user_jwt)):
    """Return current user info — authenticated via JWT Bearer token."""
    return current_user
 
 
@router.get("/me/session", response_model=UserOut)
async def get_me_session(current_user: User = Depends(get_current_user_session)):
    """Return current user info — authenticated via Redis session cookie."""
    return current_user
 