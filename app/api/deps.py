#get_current_user_jwt / session deps
from fastapi import Depends, HTTPException, status, Request, Cookie
from fastapi.security import HTTPBearer, HTTPAuthorizationCredentials
from typing import Optional
from sqlalchemy.ext.asyncio import AsyncSession
 
from app.core.jwt import verify_token_type
from app.db.session import get_db
from app.models.user import User
from app.services.user_service import get_user_by_id
from app.services.session_service import session_manager
 
bearer_scheme = HTTPBearer(auto_error=False)
 
 
async def get_current_user_jwt(
    credentials: Optional[HTTPAuthorizationCredentials] = Depends(bearer_scheme),
    db: AsyncSession = Depends(get_db),
) -> User:
    """
    Dependency: validates the Bearer JWT access token.
    Use on routes where you only need JWT (e.g. stateless API endpoints).
    """
    if not credentials:
        raise HTTPException(status_code=status.HTTP_401_UNAUTHORIZED, detail="Missing token")
 
    user_id = verify_token_type(credentials.credentials, "access")
    if not user_id:
        raise HTTPException(status_code=status.HTTP_401_UNAUTHORIZED, detail="Invalid or expired token")
 
    user = await get_user_by_id(db, int(user_id))
    if not user or not user.is_active:
        raise HTTPException(status_code=status.HTTP_401_UNAUTHORIZED, detail="User not found")
    return user
 
 
async def get_current_user_session(
    request: Request,
    db: AsyncSession = Depends(get_db),
    session_id: Optional[str] = Cookie(default=None),
) -> User:
    """
    Dependency: validates the Redis session cookie.
    Use on routes where you want server-side session control (e.g. web UIs).
    """
    if not session_id:
        raise HTTPException(status_code=status.HTTP_401_UNAUTHORIZED, detail="No session cookie")
 
    session_data = await session_manager.get_session(session_id)
    if not session_data:
        raise HTTPException(status_code=status.HTTP_401_UNAUTHORIZED, detail="Session expired or invalid")
 
    user = await get_user_by_id(db, int(session_data["user_id"]))
    if not user or not user.is_active:
        raise HTTPException(status_code=status.HTTP_401_UNAUTHORIZED, detail="User not found")
 
    # Sliding session: reset TTL on every request
    await session_manager.extend_session(session_id)
    return user
 
 
async def get_current_user(
    jwt_user: Optional[User] = Depends(get_current_user_jwt),
) -> User:
    """Combined dependency (JWT only). Swap to session variant as needed."""
    return jwt_user