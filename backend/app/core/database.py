"""SQLAlchemy asynchronous database infrastructure."""

from collections.abc import AsyncIterator
from pathlib import Path
from typing import Any

from sqlalchemy import event
from sqlalchemy.engine import make_url
from sqlalchemy.ext.asyncio import (
    AsyncEngine,
    AsyncSession,
    async_sessionmaker,
    create_async_engine,
)

from .config import settings


def ensure_database_directory(database_url: str) -> None:
    """Create the parent directory for a file-backed SQLite URL if needed."""
    parsed_url = make_url(database_url)
    if parsed_url.get_backend_name() != "sqlite":
        return

    database_path = parsed_url.database
    if not database_path or database_path == ":memory:":
        return

    Path(database_path).expanduser().resolve().parent.mkdir(
        parents=True,
        exist_ok=True,
    )


ensure_database_directory(settings.database_url)

engine: AsyncEngine = create_async_engine(settings.database_url)


@event.listens_for(engine.sync_engine, "connect")
def _enable_sqlite_foreign_keys(dbapi_connection: Any, _: Any) -> None:
    """Enable SQLite foreign-key enforcement for every new connection."""
    if engine.sync_engine.url.get_backend_name() != "sqlite":
        return

    cursor = dbapi_connection.cursor()
    try:
        cursor.execute("PRAGMA foreign_keys=ON")
    finally:
        cursor.close()


async_session_factory = async_sessionmaker(
    bind=engine,
    class_=AsyncSession,
    expire_on_commit=False,
)


async def get_db_session() -> AsyncIterator[AsyncSession]:
    """Yield a reusable async session for FastAPI dependencies."""
    async with async_session_factory() as session:
        yield session
