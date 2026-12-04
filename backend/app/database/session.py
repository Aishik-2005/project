"""Database session management with async SQLAlchemy 2.0."""
import os
from typing import AsyncGenerator
from sqlalchemy.ext.asyncio import (
    AsyncSession,
    async_sessionmaker,
    create_async_engine,
)
from sqlalchemy import create_engine
from sqlalchemy.orm import sessionmaker
from app.core.config import settings


def _resolve_async_db_url() -> str:
    url = settings.DATABASE_URL
    if os.getenv("VERCEL") and "localhost" in url:
        return "sqlite+aiosqlite:////tmp/civicpredict.db"
    if url.startswith("postgres://"):
        return url.replace("postgres://", "postgresql+asyncpg://", 1)
    if url.startswith("postgresql://"):
        return url.replace("postgresql://", "postgresql+asyncpg://", 1)
    return url


_ASYNC_DB_URL = _resolve_async_db_url()
_IS_SQLITE = _ASYNC_DB_URL.startswith("sqlite")

# Async engine for application runtime
async_engine = create_async_engine(
    _ASYNC_DB_URL,
    echo=False,
    future=True,
    pool_pre_ping=True,
    **({} if _IS_SQLITE else {"pool_size": 10, "max_overflow": 20}),
)

AsyncSessionLocal = async_sessionmaker(
    bind=async_engine,
    class_=AsyncSession,
    expire_on_commit=False,
    autoflush=False,
)

# Synchronous engine for Alembic migrations and utility scripts
def _resolve_sync_db_url() -> str:
    if os.getenv("VERCEL") and "localhost" in settings.SYNC_DATABASE_URL:
        return "sqlite:////tmp/civicpredict.db"
    if "localhost" in settings.SYNC_DATABASE_URL and "localhost" not in settings.DATABASE_URL:
        url = settings.DATABASE_URL
        if url.startswith("postgres://"):
            return url.replace("postgres://", "postgresql+psycopg2://", 1)
        if url.startswith("postgresql+asyncpg://"):
            return url.replace("postgresql+asyncpg://", "postgresql+psycopg2://", 1)
        if url.startswith("postgresql://"):
            return url.replace("postgresql://", "postgresql+psycopg2://", 1)
        return url
    return settings.SYNC_DATABASE_URL


_SYNC_DB_URL = _resolve_sync_db_url()
sync_engine = create_engine(
    _SYNC_DB_URL,
    pool_pre_ping=True,
)

SyncSessionLocal = sessionmaker(
    autocommit=False,
    autoflush=False,
    bind=sync_engine,
)


async def get_db() -> AsyncGenerator[AsyncSession, None]:
    """Dependency that yields an async database session per request."""
    async with AsyncSessionLocal() as session:
        try:
            yield session
        finally:
            await session.close()
