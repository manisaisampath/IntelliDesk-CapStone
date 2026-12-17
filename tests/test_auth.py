import asyncio
from datetime import UTC, datetime, timedelta

import jwt
import pytest
import pytest_asyncio
from fastapi import HTTPException
from httpx import ASGITransport, AsyncClient
from sqlalchemy import event, select
from sqlalchemy.ext.asyncio import AsyncSession, create_async_engine
from sqlalchemy.pool import StaticPool

from backend.app.api.deps import require_roles
from backend.app.core.base import Base
from backend.app.core.config import settings
from backend.app.core.database import get_db_session
from backend.app.core.security import (
    decode_access_token,
    hash_password,
    verify_password,
)
from backend.app.main import create_app
from backend.app.models import CANONICAL_ROLE_SEEDS, RefreshSession, Role, User


@pytest_asyncio.fixture
async def auth_client():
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
    async with AsyncSession(connection) as session:
        session.add_all([Role(id=role_id, name=name) for role_id, name in CANONICAL_ROLE_SEEDS])
        await session.commit()

    async def override_session():
        async with AsyncSession(connection, expire_on_commit=False) as session:
            yield session

    application = create_app()
    application.dependency_overrides[get_db_session] = override_session

    async with AsyncClient(
        transport=ASGITransport(app=application),
        base_url="http://testserver",
    ) as client:
        yield client, connection

    await connection.run_sync(Base.metadata.drop_all)
    await connection.close()
    await engine.dispose()


@pytest.mark.asyncio
async def test_password_hashing_and_validation() -> None:
    password_hash = hash_password("correct horse battery staple")

    assert password_hash != "correct horse battery staple"
    assert verify_password("correct horse battery staple", password_hash)
    assert not verify_password("wrong password", password_hash)
    assert not verify_password("", password_hash)
    with pytest.raises(ValueError):
        hash_password("short")


@pytest.mark.asyncio
async def test_registration_normalizes_email_and_assigns_customer(auth_client) -> None:
    client, _ = auth_client
    response = await client.post(
        "/api/v1/auth/register",
        json={
            "email": " Customer@Example.com ",
            "password": "correct horse battery staple",
            "display_name": " Customer ",
        },
    )

    assert response.status_code == 201
    body = response.json()
    assert body["email"] == "customer@example.com"
    assert body["roles"] == ["customer"]
    assert "password_hash" not in body
    assert "token_hash" not in body

    duplicate = await client.post(
        "/api/v1/auth/register",
        json={
            "email": "CUSTOMER@example.com",
            "password": "correct horse battery staple",
            "display_name": "Duplicate",
        },
    )
    assert duplicate.status_code == 409


@pytest.mark.asyncio
async def test_login_me_and_invalid_credentials(auth_client) -> None:
    client, _ = auth_client
    await client.post(
        "/api/v1/auth/register",
        json={
            "email": "customer@example.com",
            "password": "correct horse battery staple",
            "display_name": "Customer",
        },
    )

    invalid = await client.post(
        "/api/v1/auth/login",
        json={"email": "customer@example.com", "password": "wrong password"},
    )
    assert invalid.status_code == 401

    login = await client.post(
        "/api/v1/auth/login",
        json={
            "email": "CUSTOMER@example.com",
            "password": "correct horse battery staple",
        },
    )
    assert login.status_code == 200
    tokens = login.json()
    assert tokens["expires_in"] == 900
    assert tokens["token_type"] == "bearer"
    assert decode_access_token(tokens["access_token"])["type"] == "access"

    me = await client.get(
        "/api/v1/auth/me",
        headers={"Authorization": f"Bearer {tokens['access_token']}"},
    )
    assert me.status_code == 200
    assert me.json()["email"] == "customer@example.com"

    unauthorized = await client.get("/api/v1/auth/me")
    assert unauthorized.status_code == 401


@pytest.mark.asyncio
async def test_inactive_account_cannot_login_or_use_access_token(auth_client) -> None:
    client, connection = auth_client
    await client.post(
        "/api/v1/auth/register",
        json={
            "email": "inactive@example.com",
            "password": "correct horse battery staple",
            "display_name": "Inactive",
        },
    )
    login = await client.post(
        "/api/v1/auth/login",
        json={
            "email": "inactive@example.com",
            "password": "correct horse battery staple",
        },
    )
    token = login.json()

    async with AsyncSession(connection) as session:
        user = await session.scalar(select(User).where(User.email == "inactive@example.com"))
        assert user is not None
        user.is_active = False
        await session.commit()

    failed_login = await client.post(
        "/api/v1/auth/login",
        json={
            "email": "inactive@example.com",
            "password": "correct horse battery staple",
        },
    )
    assert failed_login.status_code == 401
    failed_me = await client.get(
        "/api/v1/auth/me",
        headers={"Authorization": f"Bearer {token['access_token']}"},
    )
    assert failed_me.status_code == 401


@pytest.mark.asyncio
async def test_role_dependency_denies_unapproved_roles() -> None:
    class RoleStub:
        def __init__(self, name: str) -> None:
            self.name = name

    class UserStub:
        roles = [RoleStub("customer")]

    allowed = require_roles("customer")
    denied = require_roles("administrator")
    assert await allowed(UserStub()) is not None
    with pytest.raises(HTTPException) as error:
        await denied(UserStub())
    assert getattr(error.value, "status_code", None) == 403


@pytest.mark.asyncio
async def test_refresh_rotation_reuse_and_logout(auth_client) -> None:
    client, connection = auth_client
    await client.post(
        "/api/v1/auth/register",
        json={
            "email": "customer@example.com",
            "password": "correct horse battery staple",
            "display_name": "Customer",
        },
    )
    login = await client.post(
        "/api/v1/auth/login",
        json={
            "email": "customer@example.com",
            "password": "correct horse battery staple",
        },
    )
    first_refresh = login.json()["refresh_token"]

    rotated = await client.post(
        "/api/v1/auth/refresh",
        json={"refresh_token": first_refresh},
    )
    assert rotated.status_code == 200
    second_refresh = rotated.json()["refresh_token"]
    assert second_refresh != first_refresh

    reused = await client.post(
        "/api/v1/auth/refresh",
        json={"refresh_token": first_refresh},
    )
    assert reused.status_code == 401
    family_revoked = await client.post(
        "/api/v1/auth/refresh",
        json={"refresh_token": second_refresh},
    )
    assert family_revoked.status_code == 401

    login_again = await client.post(
        "/api/v1/auth/login",
        json={
            "email": "customer@example.com",
            "password": "correct horse battery staple",
        },
    )
    access = login_again.json()
    logout = await client.post(
        "/api/v1/auth/logout",
        headers={"Authorization": f"Bearer {access['access_token']}"},
    )
    assert logout.status_code == 204
    revoked = await client.post(
        "/api/v1/auth/refresh",
        json={"refresh_token": access["refresh_token"]},
    )
    assert revoked.status_code == 401

    async with AsyncSession(connection) as session:
        sessions = list((await session.scalars(select(RefreshSession))).all())
        assert sessions
        assert first_refresh not in {session.token_hash for session in sessions}
        assert all(len(session.token_hash) == 64 for session in sessions)


@pytest.mark.asyncio
async def test_concurrent_refresh_attempts_do_not_both_succeed(auth_client) -> None:
    client, _ = auth_client
    await client.post(
        "/api/v1/auth/register",
        json={
            "email": "concurrent@example.com",
            "password": "correct horse battery staple",
            "display_name": "Concurrent",
        },
    )
    login = await client.post(
        "/api/v1/auth/login",
        json={
            "email": "concurrent@example.com",
            "password": "correct horse battery staple",
        },
    )
    refresh_token = login.json()["refresh_token"]

    responses = await asyncio.gather(
        client.post("/api/v1/auth/refresh", json={"refresh_token": refresh_token}),
        client.post("/api/v1/auth/refresh", json={"refresh_token": refresh_token}),
    )

    assert sorted(response.status_code for response in responses) == [200, 401]


@pytest.mark.asyncio
async def test_expired_and_invalid_jwt_tokens_are_rejected(auth_client) -> None:
    client, _ = auth_client
    expired = jwt.encode(
        {
            "sub": "missing-user",
            "type": "access",
            "iat": datetime.now(UTC) - timedelta(minutes=20),
            "exp": datetime.now(UTC) - timedelta(minutes=10),
        },
        settings.jwt_secret_key,
        algorithm=settings.jwt_algorithm,
    )
    response = await client.get(
        "/api/v1/auth/me",
        headers={"Authorization": f"Bearer {expired}"},
    )
    assert response.status_code == 401

    invalid = await client.get(
        "/api/v1/auth/me",
        headers={"Authorization": "Bearer not-a-jwt"},
    )
    assert invalid.status_code == 401
