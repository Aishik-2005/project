"""Pytest configuration and async test fixtures for CivicPredict."""
from typing import AsyncGenerator
import pytest
import pytest_asyncio
from httpx import AsyncClient, ASGITransport
from sqlalchemy import create_engine
from sqlalchemy.orm import Session, sessionmaker
from sqlalchemy.pool import StaticPool

from app.database.base import Base
from app.database.session import get_db
from app.main import app
from app.database.seed_data import seed_database
from app.core.security import create_access_token

# Use synchronous SQLite in-memory with an async adapter so tests run fast and
# do not depend on background thread socketpairs blocked in restricted sandboxes.
TEST_SYNC_URL = "sqlite:///:memory:"

sync_test_engine = create_engine(
    TEST_SYNC_URL,
    connect_args={"check_same_thread": False},
    poolclass=StaticPool,
)

SyncTestingSessionLocal = sessionmaker(
    bind=sync_test_engine,
    expire_on_commit=False,
    autoflush=False,
)


class AsyncSessionAdapter:
    """Lightweight async-compatible wrapper around a synchronous SQLAlchemy Session for tests."""

    def __init__(self, sync_session: Session):
        self._sync = sync_session

    def add(self, instance):
        self._sync.add(instance)

    def add_all(self, instances):
        self._sync.add_all(instances)

    async def execute(self, statement, params=None):
        return self._sync.execute(statement, params or {})

    async def flush(self):
        self._sync.flush()

    async def commit(self):
        self._sync.commit()

    async def refresh(self, instance):
        self._sync.refresh(instance)

    async def rollback(self):
        self._sync.rollback()

    async def close(self):
        self._sync.close()

    async def __aenter__(self):
        return self

    async def __aexit__(self, exc_type, exc_val, exc_tb):
        if exc_type:
            self._sync.rollback()
        self._sync.close()


class AdapterSessionMaker:
    def __call__(self):
        return AsyncSessionAdapter(SyncTestingSessionLocal())


@pytest_asyncio.fixture(scope="function")
async def db_session() -> AsyncGenerator[AsyncSessionAdapter, None]:
    Base.metadata.create_all(sync_test_engine)

    from app.database import seed_data
    orig_sessionmaker = seed_data.AsyncSessionLocal
    seed_data.AsyncSessionLocal = AdapterSessionMaker()

    await seed_database()

    adapter = AsyncSessionAdapter(SyncTestingSessionLocal())
    try:
        yield adapter
    finally:
        await adapter.close()
        Base.metadata.drop_all(sync_test_engine)
        seed_data.AsyncSessionLocal = orig_sessionmaker


@pytest_asyncio.fixture(scope="function")
async def client(db_session: AsyncSessionAdapter) -> AsyncGenerator[AsyncClient, None]:
    async def override_get_db():
        yield db_session

    app.dependency_overrides[get_db] = override_get_db

    transport = ASGITransport(app=app)
    async with AsyncClient(transport=transport, base_url="http://testserver") as ac:
        yield ac

    app.dependency_overrides.clear()


@pytest_asyncio.fixture
async def admin_token() -> str:
    """Generate a valid JWT token for the admin user."""
    return create_access_token(
        subject="1",
        role="System Administrator",
        department_id=None,
        ward_id=None,
    )


@pytest_asyncio.fixture
async def auth_headers(admin_token: str) -> dict:
    return {"Authorization": f"Bearer {admin_token}"}
