# app/features/auth/dependencies.py
from typing import Union, List
from fastapi import Depends, HTTPException, status
from app.features.auth.service import get_current_user
from app.features.users.models import User
from app.core.permissions import has_permission

class PermissionChecker:
    """
    Flexible dependency to check for one or multiple permissions.
    """
    def __init__(self, permissions: Union[str, List[str]], any_of: bool = False):
        # Always treat as a list internally for consistency
        self.permissions = [permissions] if isinstance(permissions, str) else permissions
        self.any_of = any_of

    def __call__(self, user: User = Depends(get_current_user)) -> User:
        user_role_names = [role.name for role in user.roles]
        
        if not has_permission(user_role_names, self.permissions, self.any_of):
            logic_label = "any of" if self.any_of else "all of"
            raise HTTPException(
                status_code=status.HTTP_403_FORBIDDEN,
                detail=f"Missing {logic_label} these permissions: {self.permissions}"
            )
            
        return user