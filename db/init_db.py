"""
Database initialization script
Creates database tables and enables pgvector extension
"""
import asyncio
from sqlalchemy import text
from db.models import Base
from db.session import engine
from config import settings
from loguru import logger


async def init_db():
    """Initialize database with pgvector extension and create all tables"""
    logger.info("Initializing database...")
    
    async with engine.begin() as conn:
        # Enable pgvector extension
        logger.info("Enabling pgvector extension...")
        await conn.execute(text('CREATE EXTENSION IF NOT EXISTS vector'))
        
        # Create full-text search indexes for hybrid search
        logger.info("Creating database tables...")
        await conn.run_sync(Base.metadata.create_all)
        
        # Create GIN index for full-text search on facts.statement
        logger.info("Creating full-text search index...")
        await conn.execute(text(
            "CREATE INDEX IF NOT EXISTS facts_statement_gin_idx "
            "ON facts USING GIN (to_tsvector('english', statement))"
        ))
        
        logger.info("Database initialization complete!")


async def drop_all():
    """Drop all tables (use with caution!)"""
    logger.warning("Dropping all tables...")
    async with engine.begin() as conn:
        await conn.run_sync(Base.metadata.drop_all)
    logger.warning("All tables dropped!")


if __name__ == "__main__":
    # Run database initialization
    asyncio.run(init_db())
