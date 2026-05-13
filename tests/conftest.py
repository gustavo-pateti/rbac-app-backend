# tests/conftest.py
import pytest
from typing import AsyncGenerator
from httpx import AsyncClient, ASGITransport
from sqlalchemy.pool import NullPool
from sqlalchemy.ext.asyncio import AsyncSession, create_async_engine, async_sessionmaker

from app.main import app
from app.core.database import Base, get_db
from app.core.config import settings

# Test Database URL
TEST_DATABASE_URL = settings.DATABASE_URL + "_test"

# NullPool avoids "Task pending" and "NoneType" errors by not reusing connections
engine_test = create_async_engine(
    TEST_DATABASE_URL, 
    poolclass=NullPool,
    future=True
)

AsyncSessionTesting = async_sessionmaker(
    bind=engine_test, 
    class_=AsyncSession, 
    expire_on_commit=False
)

@pytest.fixture(autouse=True)
async def setup_db():
    """Drops and recreates tables for every single test to ensure isolation."""
    async with engine_test.begin() as conn:
        await conn.run_sync(Base.metadata.drop_all)
        await conn.run_sync(Base.metadata.create_all)
    yield
    # No teardown here to avoid connection closing race conditions

@pytest.fixture
async def db_session() -> AsyncGenerator[AsyncSession, None]:
    """Provides a fresh, isolated session."""
    async with AsyncSessionTesting() as session:
        yield session
        # Ensure any pending transaction is rolled back before closing
        await session.rollback()

@pytest.fixture
async def client(db_session: AsyncSession) -> AsyncGenerator[AsyncClient, None]:
    """FastAPI client with DB dependency override."""
    def _get_test_db():
        yield db_session

    app.dependency_overrides[get_db] = _get_test_db
    async with AsyncClient(transport=ASGITransport(app=app), base_url="http://test") as ac:
        yield ac
    app.dependency_overrides.clear()