from collections.abc import AsyncGenerator

import pytest_asyncio
from sqlalchemy.ext.asyncio import AsyncSession, async_sessionmaker, create_async_engine

from app.database.models import Base

# Use in-memory SQLite for tests
TEST_DATABASE_URL = "sqlite+aiosqlite:///:memory:"

test_engine = create_async_engine(TEST_DATABASE_URL, echo=False)
test_session_maker = async_sessionmaker(test_engine, expire_on_commit=False)


@pytest_asyncio.fixture(scope="function")
async def db_session() -> AsyncGenerator[AsyncSession, None]:
    async with test_engine.begin() as conn:
        await conn.run_sync(Base.metadata.create_all)

    async with test_session_maker() as session:
        yield session

    async with test_engine.begin() as conn:
        await conn.run_sync(Base.metadata.drop_all)


SAMPLE_API_RESPONSE = {
    "vin": "3VV3B7AXXLM019458",
    "mark": "VOLKSWAGEN",
    "model": "TIGUAN",
    "year": 2020,
    "title": "2020 VOLKSWAGEN TIGUAN",
    "container": True,
    "containerNumber": "MRSU5056890",
    "vehicleInRoadStatus": 0,
    "pickupDate": "2026-01-08T00:08:28.570831",
    "dateOfWarehouse": "2026-01-12T00:03:40.7571086",
    "loadingDate": "2026-01-26T00:00:00",
    "statusHistory": [
        {"id": 442484, "status": 0, "createdAt": "2026-01-06T17:25:43"},
        {"id": 446024, "status": 1, "createdAt": "2026-01-08T00:08:28.570831"},
        {"id": 448943, "status": 2, "createdAt": "2026-01-09T15:28:19.0259314"},
        {"id": 449999, "status": 3, "createdAt": "2026-01-15T16:56:57.1847349"},
    ],
}
