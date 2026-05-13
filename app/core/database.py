# app/core/database.py
from datetime import datetime
from typing import AsyncGenerator

from sqlalchemy import DateTime, BigInteger
from sqlalchemy.ext.asyncio import create_async_engine, async_sessionmaker, AsyncSession
from sqlalchemy.orm import DeclarativeBase, Mapped, mapped_column
from sqlalchemy.sql import func

from app.core.config import settings

# --- Engine Configuration ---
# Create the async engine for PostgreSQL using asyncpg driver
engine = create_async_engine(
    settings.DATABASE_URL,
    echo=False,
    future=True,
    pool_size=20,
    max_overflow=10
)

# --- Session Factory ---
# expire_on_commit=False prevents SQLAlchemy from trying to refresh objects
# outside of an active session, which is required for async patterns.
SessionLocal = async_sessionmaker(
    bind=engine,
    class_=AsyncSession,
    expire_on_commit=False,
    autocommit=False,
    autoflush=False
)

# --- Audit Mixin ---
class TimestampMixin:
    """
    Mixin to automatically add creation and update timestamps.
    server_default=func.now() ensures the database (PostgreSQL) sets the time in UTC.
    """
    created_at: Mapped[datetime] = mapped_column(
        DateTime(timezone=True), 
        server_default=func.now(),
        sort_order=99  # Places the column at the end of the table
    )
    updated_at: Mapped[datetime] = mapped_column(
        DateTime(timezone=True), 
        server_default=func.now(), 
        onupdate=func.now(),
        sort_order=100
    )

# --- Base Class ---
class Base(DeclarativeBase):
    """Base class for all SQLAlchemy models."""
    pass

# --- Dependency ---
async def get_db() -> AsyncGenerator[AsyncSession, None]:
    """Dependency to provide an async database session to FastAPI endpoints."""
    async with SessionLocal() as session:
        try:
            yield session
        finally:
            await session.close()