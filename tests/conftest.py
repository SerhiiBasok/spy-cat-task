import pytest
from decimal import Decimal
from typing import AsyncGenerator
from unittest.mock import AsyncMock, patch

from fastapi.testclient import TestClient
from httpx import AsyncClient, ASGITransport
from sqlalchemy import event
from sqlalchemy.ext.asyncio import AsyncSession, async_sessionmaker, create_async_engine
from sqlalchemy.pool import StaticPool

from app.db.base import Base
from app.db.session import get_postgresql_db
from app.main import app


# Test database URL (SQLite in-memory for tests)
TEST_DATABASE_URL = "sqlite+aiosqlite:///:memory:"

# Create test engine
test_engine = create_async_engine(
    TEST_DATABASE_URL,
    connect_args={"check_same_thread": False},
    poolclass=StaticPool,
)

# Create test session factory
TestSessionLocal = async_sessionmaker(
    bind=test_engine,
    class_=AsyncSession,
    autoflush=False,
    expire_on_commit=False,
)


@pytest.fixture(scope="function")
async def db_session() -> AsyncGenerator[AsyncSession, None]:
    """Create a fresh database session for each test."""
    # Create tables
    async with test_engine.begin() as conn:
        await conn.run_sync(Base.metadata.create_all)

    async with TestSessionLocal() as session:
        yield session

    # Drop tables after test
    async with test_engine.begin() as conn:
        await conn.run_sync(Base.metadata.drop_all)


@pytest.fixture(scope="function")
async def client(db_session: AsyncSession) -> AsyncGenerator[AsyncClient, None]:
    """Create test client with database session override."""

    async def override_get_db():
        yield db_session

    app.dependency_overrides[get_postgresql_db] = override_get_db

    async with AsyncClient(
        transport=ASGITransport(app=app),
        base_url="http://test"
    ) as ac:
        yield ac

    app.dependency_overrides.clear()


@pytest.fixture
def mock_breed_validation():
    """Mock TheCatAPI breed validation to always succeed."""
    with patch(
        "app.services.breed_validation_service.BreedValidationService.validate_breed",
        new_callable=AsyncMock
    ) as mock:
        mock.return_value = None
        yield mock


@pytest.fixture
def mock_breed_validation_fail():
    """Mock TheCatAPI breed validation to always fail."""
    from app.exceptions import ValidationException

    with patch(
        "app.services.breed_validation_service.BreedValidationService.validate_breed",
        new_callable=AsyncMock
    ) as mock:
        mock.side_effect = ValidationException("Invalid breed: FakeBreed. Breed not found in TheCatAPI.")
        yield mock


@pytest.fixture
def mock_breed_api_unavailable():
    """Mock TheCatAPI to be unavailable."""
    from app.exceptions import ExternalServiceException

    with patch(
        "app.services.breed_validation_service.BreedValidationService.validate_breed",
        new_callable=AsyncMock
    ) as mock:
        mock.side_effect = ExternalServiceException("TheCatAPI request timed out. Please try again later.")
        yield mock


@pytest.fixture
def valid_cat_data() -> dict:
    """Valid spy cat creation data."""
    return {
        "name": "Whiskers",
        "years_of_experience": 5,
        "breed": "Persian",
        "salary": "5000.00"
    }


@pytest.fixture
def valid_mission_data() -> dict:
    """Valid mission creation data with targets."""
    return {
        "targets": [
            {"name": "Target Alpha", "country": "Germany", "notes": "Initial intel"},
            {"name": "Target Beta", "country": "France", "notes": ""},
        ]
    }


@pytest.fixture
def single_target_mission_data() -> dict:
    """Mission with single target."""
    return {
        "targets": [
            {"name": "Solo Target", "country": "Italy", "notes": "Single target mission"}
        ]
    }


@pytest.fixture
def max_targets_mission_data() -> dict:
    """Mission with maximum 3 targets."""
    return {
        "targets": [
            {"name": "Target 1", "country": "UK", "notes": ""},
            {"name": "Target 2", "country": "Spain", "notes": ""},
            {"name": "Target 3", "country": "Poland", "notes": ""},
        ]
    }
