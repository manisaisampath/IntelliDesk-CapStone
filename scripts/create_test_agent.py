"""Create a development-only support agent using the configured local database.

Run from the backend directory with:
    python ../scripts/create_test_agent.py
"""

from __future__ import annotations

import asyncio
import getpass
import sys
from pathlib import Path

from sqlalchemy import select
from sqlalchemy.exc import IntegrityError
from sqlalchemy.ext.asyncio import AsyncSession

REPOSITORY_ROOT = Path(__file__).resolve().parents[1]
sys.path.insert(0, str(REPOSITORY_ROOT))

from backend.app.core.database import async_session_factory, engine  # noqa: E402
from backend.app.core.security import hash_password  # noqa: E402
from backend.app.models import Role, User, UserRole  # noqa: E402
from backend.app.schemas.auth import RegisterRequest  # noqa: E402


async def create_test_agent_account(
    session: AsyncSession,
    email: str,
    password: str,
    display_name: str,
) -> User | None:
    """Create a support-agent account, returning None when its email exists."""
    request = RegisterRequest(
        email=email,
        password=password,
        display_name=display_name,
    )
    existing = await session.scalar(select(User).where(User.email == request.email))
    if existing is not None:
        return None

    role = await session.scalar(select(Role).where(Role.name == "support_agent"))
    if role is None:
        raise RuntimeError(
            "The support_agent role is not seeded. Apply the backend Alembic migrations first."
        )

    user = User(
        email=request.email,
        password_hash=hash_password(request.password),
        display_name=request.display_name,
    )
    user.role_assignments.append(UserRole(role=role))
    session.add(user)
    try:
        await session.commit()
    except IntegrityError:
        await session.rollback()
        existing = await session.scalar(select(User).where(User.email == request.email))
        if existing is not None:
            return None
        raise
    return user


async def create_interactively() -> int:
    """Prompt for development credentials and create one local test agent."""
    if engine.sync_engine.url.get_backend_name() != "sqlite":
        print("Refusing to create a test agent: the configured database is not local SQLite.")
        return 2

    print("Development-only support agent setup (password input is hidden).")
    email = input("Email address: ").strip()
    display_name = input("Display name: ").strip()
    if input("Type CREATE to continue in the configured local database: ").strip() != "CREATE":
        print("Cancelled; no account was created.")
        return 0

    password = getpass.getpass("Password (8–128 characters): ")
    confirmation = getpass.getpass("Confirm password: ")
    if password != confirmation:
        print("Passwords do not match; no account was created.")
        return 2

    try:
        async with async_session_factory() as session:
            user = await create_test_agent_account(session, email, password, display_name)
    except ValueError as error:
        print(f"Account was not created: {error}")
        return 2
    except RuntimeError as error:
        print(f"Account was not created: {error}")
        return 2
    except IntegrityError:
        print("Account was not created because the database rejected the operation.")
        return 2

    if user is None:
        print("An account with that email already exists; no changes were made.")
        return 0

    print(f"Development support-agent account created for {user.email}.")
    return 0


if __name__ == "__main__":
    try:
        raise SystemExit(asyncio.run(create_interactively()))
    finally:
        asyncio.run(engine.dispose())
