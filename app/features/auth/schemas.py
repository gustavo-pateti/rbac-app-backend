from pydantic import BaseModel, Field
from typing import List, Optional

class Token(BaseModel):
    access_token: str
    token_type: str
    roles: List[str] = Field(..., description="List of assigned roles")
    permissions: List[str] = Field(..., description="Calculated permissions for the user")

class TokenData(BaseModel):
    user_id: Optional[int] = None 
    email: Optional[str] = None
    roles: List[str] = []