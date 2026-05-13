# app/core/config.py
from pydantic_settings import BaseSettings, SettingsConfigDict
from pydantic import Field
from typing import List, Optional

class Settings(BaseSettings):
    # App Settings
    PROJECT_NAME: str = "Notas al Margen API"
    VERSION: str = "1.0.0"
    API_V1_STR: str = "/api/v1"
    
    # Security
    # We provide a default type hint but allow Pydantic to load it.
    # Using cast or a default None with a type hint tells MyPy it's handled.
    SECRET_KEY: str = Field(default="placeholder-for-mypy", validation_alias="SECRET_KEY")
    ALGORITHM: str = "HS256"
    ACCESS_TOKEN_EXPIRE_MINUTES: int = 60 * 24 * 8  # 8 days
    
    # Database
    DATABASE_URL: str = Field(default="postgresql+asyncpg://user:pass@localhost/db", validation_alias="DATABASE_URL")

    # CORS
    BACKEND_CORS_ORIGINS: List[str] = ["http://localhost:3000"]

    model_config = SettingsConfigDict(
        env_file=".env", 
        env_ignore_empty=True, 
        extra="ignore"
    )

# The arguments will be loaded from .env by Pydantic at runtime.
settings = Settings()