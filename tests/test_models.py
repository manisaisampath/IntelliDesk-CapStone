from datetime import UTC, datetime, timedelta
from hashlib import sha256

import pytest
import pytest_asyncio
from sqlalchemy import event, select
from sqlalchemy.exc import IntegrityError
from sqlalchemy.ext.asyncio import AsyncSession, create_async_engine
from sqlalchemy.orm import selectinload
from sqlalchemy.pool import StaticPool

from backend.app.core.base import Base
from backend.app.models import (
    CANONICAL_ROLE_SEEDS,
    RefreshSession,
    Role,
    User,
    UserRole,
)


@pytest_asyncio.fixture
async def database_connection():
    engine = create_async_engine(
        "sqlite+aiosqlite:///:memory:",
        connect_args={"check_same_thread": False},
        poolclass=StaticPool,
    )

    @event.listens_for(engine.sync_engine, "connect")
    def enable_foreign_keys(dbapi_connection, _):
        cursor = dbapi_connection.cursor()
        try:
            cursor.execute("PRAGMA foreign_keys=ON")
        finally:
            cursor.close()

    connection = await engine.connect()
    await connection.run_sync(Base.metadata.create_all)

    yield connection

    await connection.run_sync(Base.metadata.drop_all)
    await connection.close()
    await engine.dispose()


def make_user(email: str = "user@example.com") -> User:
    return User(
        email=email,
        password_hash="argon2$test-hash",
        display_name="Test User",
    )


@pytest.mark.asyncio
async def test_canonical_role_seed_definitions_are_fixed() -> None:
    assert CANONICAL_ROLE_SEEDS == (
        (1, "customer"),
        (2, "support_agent"),
        (3, "support_manager"),
        (4, "administrator"),
        (5, "evaluator"),
    )


@pytest.mark.asyncio
async def test_user_role_relationship_and_refresh_session_creation(
    database_connection,
) -> None:
    async with AsyncSession(database_connection, expire_on_commit=False) as session:
        role = Role(id=1, name="customer")
        administrator = make_user("admin@example.com")
        user = make_user()
        assignment = UserRole(user=user, role=role, granted_by_user=administrator)
        refresh_session = RefreshSession(
            user=user,
            token_hash=sha256(b"refresh-token").hexdigest(),
            expires_at=datetime.now(UTC) + timedelta(days=30),
        )
        session.add_all([role, administrator, user, assignment, refresh_session])
        await session.commit()

        loaded_user = await session.scalar(
            select(User)
            .options(selectinload(User.roles), selectinload(User.refresh_sessions))
            .where(User.email == user.email)
        )

        assert loaded_user is not None
        assert [loaded_role.name for loaded_role in loaded_user.roles] == ["customer"]
        assert len(loaded_user.refresh_sessions) == 1
        assert assignment.granted_by_user is administrator


@pytest.mark.asyncio
async def test_user_email_is_unique(database_connection) -> None:
    async with AsyncSession(database_connection) as session:
        session.add_all([make_user(), make_user("USER@example.com")])

        with pytest.raises(IntegrityError):
            await session.commit()


@pytest.mark.asyncio
async def test_foreign_keys_reject_orphaned_records(database_connection) -> None:
    async with AsyncSession(database_connection) as session:
        session.add(UserRole(user_id="missing-user", role_id=1))

        with pytest.raises(IntegrityError):
            await session.commit()


@pytest.mark.asyncio
async def test_refresh_session_constraints(database_connection) -> None:
    now = datetime.now(UTC)

    async with AsyncSession(database_connection) as session:
        user = make_user()
        session.add(user)
        await session.flush()
        session.add(
            RefreshSession(
                user_id=user.id,
                token_hash="a" * 64,
                created_at=now,
                expires_at=now - timedelta(seconds=1),
            )
        )

        with pytest.raises(IntegrityError):
            await session.commit()
