# app/features/users/schemas.py
from pydantic import BaseModel, EmailStr, Field, ConfigDict, field_validator, model_validator
from typing import List, Optional, Any
from app.core.roles import RoleName
from app.core.permissions import ROLE_PERMISSIONS

class UserBase(BaseModel):
    email: EmailStr

class UserRegister(UserBase):
    """Schema for new user registration with extra validation."""
    password: str = Field(..., min_length=8, description="Password must be at least 8 characters")
    # Could add confirm_password here and a model_validator to check they match

class UserUpdate(BaseModel):
    """Schema for updates. Fields are optional to support PATCH requests."""
    email: Optional[EmailStr] = None
    is_active: Optional[bool] = None
    # Suggestion: Add roles here if an admin needs to change a user's role
    roles: Optional[List[str]] = None

class UserResponse(UserBase):
    id: int
    is_active: bool
    roles: List[RoleName]
    permissions: List[str] = [] 

    model_config = ConfigDict(
        from_attributes=True,
        # This helps the frontend generator understand the structure
        json_schema_extra={
            "example": {
                "id": 1,
                "email": "user@example.com",
                "is_active": True,
                "roles": ["Admin"],
                "permissions": ["*"]
            }
        }
    )

    @field_validator("roles", mode="before")
    @classmethod
    def transform_roles(cls, v: Any) -> List[str]:
        """
        Extract name from Role objects. 
        Returns strings so it can be validated against RoleName Enum.
        """
        if isinstance(v, list):
            return [role.name if hasattr(role, "name") else str(role) for role in v]
        return v

    @model_validator(mode="after")
    def compute_permissions(self) -> "UserResponse":
        """
        Calculates permissions based on the roles already validated.
        Using model_validator ensures we have access to the final 'roles' list.
        """
        current_roles = self.roles
        perms = set()
        
        for role_name in current_roles:
            role_perms = ROLE_PERMISSIONS.get(role_name, [])
            if "*" in role_perms:
                self.permissions = ["*"]
                return self
            perms.update(role_perms)
            
        self.permissions = list(perms)
        return self