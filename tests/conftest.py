"""
Pytest configuration and fixtures
"""
import pytest
import asyncio
from sqlalchemy.ext.asyncio import create_async_engine, AsyncSession, async_sessionmaker
from sqlalchemy import text
from typing import AsyncGenerator

from db.models import Base
from config import settings


# Test database URL (use separate test database)
TEST_DATABASE_URL = "postgresql+asyncpg://truthlayer:truthlayer_dev_2024@localhost:5432/truthlayer_test"


@pytest.fixture(scope="session")
def event_loop():
    """Create an event loop for the test session"""
    loop = asyncio.get_event_loop_policy().new_event_loop()
    yield loop
    loop.close()


@pytest.fixture(scope="session")
async def test_engine():
    """Create test database engine"""
    engine = create_async_engine(
        TEST_DATABASE_URL,
        echo=False,
        pool_pre_ping=True,
    )
    
    # Create test database if it doesn't exist
    async with engine.begin() as conn:
        await conn.execute(text('CREATE EXTENSION IF NOT EXISTS vector'))
        await conn.run_sync(Base.metadata.drop_all)
        await conn.run_sync(Base.metadata.create_all)
        
        # Create full-text search index
        await conn.execute(text(
            "CREATE INDEX IF NOT EXISTS facts_statement_gin_idx "
            "ON facts USING GIN (to_tsvector('english', statement))"
        ))
    
    yield engine
    
    # Cleanup
    async with engine.begin() as conn:
        await conn.run_sync(Base.metadata.drop_all)
    
    await engine.dispose()


@pytest.fixture
async def db_session(test_engine) -> AsyncGenerator[AsyncSession, None]:
    """Provide a database session for tests"""
    async_session = async_sessionmaker(
        test_engine,
        class_=AsyncSession,
        expire_on_commit=False,
    )
    
    async with async_session() as session:
        yield session
        await session.rollback()


@pytest.fixture
def sample_fda_label():
    """Sample FDA drug label data for testing"""
    return {
        "id": "test-label-12345678",
        "openfda": {
            "generic_name": ["ibuprofen"],
            "brand_name": ["Advil"]
        },
        "dosage_and_administration": [
            "The maximum daily dose of ibuprofen is 3200mg for adults. Take with food to reduce stomach irritation."
        ],
        "contraindications": [
            "Contraindicated in patients with known hypersensitivity to ibuprofen or aspirin."
        ],
        "warnings": [
            "May increase risk of cardiovascular events. Use lowest effective dose for shortest duration."
        ],
        "indications_and_usage": [
            "Indicated for relief of mild to moderate pain, fever, and inflammation."
        ]
    }
