import pytest
from sqlalchemy import text
from sqlalchemy.ext.asyncio import AsyncSession

from backend.app.core.database import engine, get_db_session


@pytest.mark.asyncio
async def test_sqlite_foreign_keys_are_enabled() -> None:
    async with engine.connect() as connection:
        result = await connection.exec_driver_sql("PRAGMA foreign_keys")

        assert result.scalar_one() == 1


@pytest.mark.asyncio
async def test_database_session_dependency_connects() -> None:
    session_generator = get_db_session()
    session = await anext(session_generator)

    try:
        assert isinstance(session, AsyncSession)
        result = await session.execute(text("SELECT 1"))

        assert result.scalar_one() == 1
    finally:
        await session_generator.aclose()
