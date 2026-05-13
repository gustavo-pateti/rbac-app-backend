# app/features/auth/service.py
from fastapi import Depends, HTTPException, status
from fastapi.security import OAuth2PasswordBearer
from jose import jwt, JWTError
from sqlalchemy.ext.asyncio import AsyncSession

from app.core.config import settings
from app.core.database import get_db
from app.core.permissions import ROLE_PERMISSIONS
from app.features.users.service import UserService
from app.features.users.models import User
from .schemas import TokenData

# Standard path for OAuth2 authentication
oauth2_scheme = OAuth2PasswordBearer(tokenUrl=f"{settings.API_V1_STR}/auth/login")

def get_user_permissions(roles: list) -> list[str]:
    """Calculate and return a unique list of permissions based on assigned roles."""
    permissions = set()
    for role in roles:
        role_perms = ROLE_PERMISSIONS.get(role.name, [])
        if "*" in role_perms:
            return ["*"] # Wildcard admin access
        permissions.update(role_perms)
    return list(permissions)

async def get_current_user(
    token: str = Depends(oauth2_scheme), 
    db: AsyncSession = Depends(get_db)
) -> User:
    """Validate the provided JWT token and return the authenticated user."""
    credentials_exception = HTTPException(
        status_code=status.HTTP_401_UNAUTHORIZED,
        detail="Could not validate credentials",
        headers={"WWW-Authenticate": "Bearer"},
    )
    
    try:
        payload = jwt.decode(token, settings.SECRET_KEY, algorithms=[settings.ALGORITHM])
        token_sub = payload.get("sub")
        token_roles = payload.get("roles", [])

        if not isinstance(token_sub, str):
            raise credentials_exception
        
        token_data = TokenData(email=token_sub, roles=token_roles)
    except JWTError:
        raise credentials_exception

    user = await UserService.get_by_email(db, email=token_data.email)
    if user is None or not user.is_active:
        raise credentials_exception
    
    return user

async def get_current_active_admin(
    current_user: User = Depends(get_current_user)
) -> User:
    """RBAC Guard: Verify if the authenticated user has administrative privileges."""
    permissions = get_user_permissions(current_user.roles)
    
    if "*" not in permissions:
        raise HTTPException(
            status_code=status.HTTP_403_FORBIDDEN,
            detail="The user does not have enough privileges"
        )
        
    return current_user