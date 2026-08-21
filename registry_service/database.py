"""
Database configuration and session management for the Dynamic Agent Registry Service.
Supports PostgreSQL (via asyncpg/postgresql) and local SQLite fallback (via aiosqlite).
"""

import os
import logging
from sqlalchemy.ext.asyncio import create_async_engine, AsyncSession
from sqlalchemy.orm import sessionmaker
from registry_service.models import Base

logger = logging.getLogger("registry_service.database")

# Environment variable DATABASE_URL defaults to local SQLite file if PostgreSQL is not specified
RAW_DB_URL = os.getenv("DATABASE_URL", "sqlite+aiosqlite:///./registry.db")

# Convert standard postgres:// or postgresql:// to postgresql+asyncpg:// for SQLAlchemy async driver
if RAW_DB_URL.startswith("postgresql://") or RAW_DB_URL.startswith("postgres://"):
    DATABASE_URL = RAW_DB_URL.replace("postgresql://", "postgresql+asyncpg://").replace("postgres://", "postgresql+asyncpg://")
else:
    DATABASE_URL = RAW_DB_URL

logger.info(f"Registry Database Engine connecting to: {DATABASE_URL}")

# Create Async Engine
engine = create_async_engine(
    DATABASE_URL,
    echo=False,
    future=True
)

# Async Session Factory
AsyncSessionLocal = sessionmaker(
    engine,
    class_=AsyncSession,
    expire_on_commit=False
)


async def init_db():
    """Initializes database tables on application startup."""
    async with engine.begin() as conn:
        await conn.run_sync(Base.metadata.create_all)
    logger.info("Database tables initialized successfully.")


async def get_db():
    """FastAPI Dependency providing an async database session."""
    async with AsyncSessionLocal() as session:
        try:
            yield session
        finally:
            await session.close()
