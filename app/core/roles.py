# app/core/roles.py
from enum import Enum

class RoleName(str, Enum):
    """
    Centralized role names. Inheriting from str allows 
    automatic serialization in JSON responses.
    """
    ADMIN = "Admin"
    WRITER = "Writer"
    READER = "Reader"