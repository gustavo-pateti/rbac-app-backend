# app/features/users/router.py
from fastapi import APIRouter, Depends, HTTPException, status
from sqlalchemy.ext.asyncio import AsyncSession
from typing import List

from app.core.database import get_db
from app.features.auth.service import get_current_active_admin
from app.features.users.service import UserService
from app.features.users.models import User
from app.features.users.schemas import UserResponse, UserUpdate

router = APIRouter(prefix="/users", tags=["Users"])

@router.get("", response_model=List[UserResponse])
async def read_users(
    skip: int = 0,
    limit: int = 10,
    db: AsyncSession = Depends(get_db),
    admin_user: User = Depends(get_current_active_admin)
):
    """
    Retrieve all users. Restricted to Administrative accounts.
    """
    return await UserService.get_all(db, skip=skip, limit=limit)

@router.patch("/{user_id}", response_model=UserResponse)
async def update_user(
    user_id: int,
    user_data: UserUpdate,
    db: AsyncSession = Depends(get_db),
    admin_user: User = Depends(get_current_active_admin)
):
    """
    Update user profile or status. Restricted to Administrative accounts.
    """
    db_user = await UserService.update(db, user_id=user_id, schema=user_data)
    if not db_user:
        raise HTTPException(status_code=404, detail="User not found")
    return db_user

@router.delete("/{user_id}", status_code=status.HTTP_204_NO_CONTENT)
async def disable_user(
    user_id: int,
    db: AsyncSession = Depends(get_db),
    admin_user: User = Depends(get_current_active_admin)
):
    """
    Deactivate a user account (Soft Delete). Restricted to Administrative accounts.
    """
    success = await UserService.toggle_active(db, user_id=user_id, active=False)
    if not success:
        raise HTTPException(status_code=404, detail="User not found")
    return None