# app/features/auth/router.py
from fastapi import APIRouter, Depends, HTTPException, status
from fastapi.security import OAuth2PasswordRequestForm
from sqlalchemy.ext.asyncio import AsyncSession
from datetime import timedelta

from app.core.database import get_db
from app.core.security import create_access_token
from app.core.config import settings

# Import UserService and the shared User model
from app.features.users.service import UserService
from app.features.users.models import User

# Import schemas from the users feature
from app.features.users.schemas import UserRegister, UserResponse
from .schemas import Token

# Import auth logic helpers
from app.features.auth.service import get_current_user, get_user_permissions 

router = APIRouter(prefix="/auth", tags=["Authentication"])

@router.post("/register", response_model=UserResponse, status_code=status.HTTP_201_CREATED)
async def register(user_in: UserRegister, db: AsyncSession = Depends(get_db)):
    """
    Public endpoint: Register a new user. 
    Checks for email availability and assigns the default role.
    """
    # 1. Check if user already exists
    user_exists = await UserService.get_by_email(db, email=user_in.email)
    if user_exists:
        raise HTTPException(status_code=400, detail="Email already registered.")
    
    # 2. Create user (UserService handles hashing and default 'Reader' role)
    new_user = await UserService.create(db, email=user_in.email, password=user_in.password)
    
    # 3. Transform role objects and calculate permissions for the response
    user_roles = [r.name for r in new_user.roles]
    user_permissions = get_user_permissions(new_user.roles)
    
    return {
        "id": new_user.id,
        "email": new_user.email,
        "is_active": new_user.is_active,
        "roles": user_roles,
        "permissions": user_permissions
    }

@router.post("/login", response_model=Token)
async def login(
    form_data: OAuth2PasswordRequestForm = Depends(), 
    db: AsyncSession = Depends(get_db)
):
    """
    Public endpoint: Authenticate user and return a JWT access token.
    Includes roles and permissions for frontend capabilities.
    """
    # 1. Validate credentials via service
    user = await UserService.authenticate(db, email=form_data.username, password=form_data.password)
    if not user:
        raise HTTPException(
            status_code=status.HTTP_401_UNAUTHORIZED,
            detail="Incorrect email or password",
            headers={"WWW-Authenticate": "Bearer"},
        )
    
    # 2. Check if user is active
    if not user.is_active:
        raise HTTPException(
            status_code=status.HTTP_401_UNAUTHORIZED,
            detail="Account is deactivated",
            headers={"WWW-Authenticate": "Bearer"},
        )
    
    # 3. Extract roles and calculate permissions
    user_role_names = [r.name for r in user.roles]
    user_permissions = get_user_permissions(user.roles)
    
    # 3. Generate JWT (roles are included in the payload for backend RBAC guards)
    access_token_expires = timedelta(minutes=settings.ACCESS_TOKEN_EXPIRE_MINUTES)
    access_token = create_access_token(
        data={"sub": user.email, "roles": user_role_names}, 
        expires_delta=access_token_expires
    )
    
    return {
        "access_token": access_token, 
        "token_type": "bearer", 
        "roles": user_role_names,
        "permissions": user_permissions
    }

@router.get("/me", response_model=UserResponse)
async def read_user_me(
    current_user: User = Depends(get_current_user)
):
    """
    Returns the currently authenticated user's profile and permissions.
    """
    # 1. Transform roles from objects to a list of strings
    user_roles = [role.name for role in current_user.roles]
    
    # 2. Calculate permissions using the centralized helper
    user_permissions = get_user_permissions(current_user.roles)
    
    # 3. Return data matching UserResponse schema
    return {
        "id": current_user.id,
        "email": current_user.email,
        "is_active": current_user.is_active,
        "roles": user_roles,
        "permissions": user_permissions
    }