"""Authentication and refresh-session service operations."""

from datetime import UTC, datetime, timedelta

from sqlalchemy import select, update
from sqlalchemy.exc import IntegrityError
from sqlalchemy.ext.asyncio import AsyncSession
from sqlalchemy.orm import selectinload

from ..core.config import settings
from ..core.security import (
    create_access_token,
    generate_refresh_token,
    hash_password,
    hash_refresh_token,
)
from ..models import CANONICAL_ROLE_SEEDS, RefreshSession, Role, User, UserRole


def user_role_names(user: User) -> list[str]:
    """Return trusted role names in deterministic order."""
    return sorted(role.name for role in user.roles)


async def load_user_by_email(session: AsyncSession, email: str) -> User | None:
    """Load a user and its trusted role assignments by normalized email."""
    result = await session.execute(
        select(User).options(selectinload(User.roles)).where(User.email == email)
    )
    return result.scalar_one_or_none()


async def load_user_by_id(session: AsyncSession, user_id: str) -> User | None:
    """Load a user and its trusted role assignments by ID."""
    result = await session.execute(
        select(User).options(selectinload(User.roles)).where(User.id == user_id)
    )
    return result.scalar_one_or_none()


async def customer_role(session: AsyncSession) -> Role:
    """Load the seeded customer role."""
    result = await session.execute(select(Role).where(Role.id == CANONICAL_ROLE_SEEDS[0][0]))
    role = result.scalar_one_or_none()
    if role is None:
        raise RuntimeError("Canonical roles have not been seeded")
    return role


async def register_customer(
    session: AsyncSession,
    email: str,
    password: str,
    display_name: str,
) -> User:
    """Register a customer and assign only the canonical customer role."""
    role = await customer_role(session)
    user = User(
        email=email,
        password_hash=hash_password(password),
        display_name=display_name,
    )
    user.role_assignments.append(UserRole(role=role))
    session.add(user)
    try:
        await session.commit()
    except IntegrityError:
        await session.rollback()
        raise
    loaded_user = await load_user_by_id(session, user.id)
    if loaded_user is None:
        raise RuntimeError("Registered user could not be reloaded")
    return loaded_user


async def issue_tokens(session: AsyncSession, user: User) -> tuple[str, str]:
    """Issue an access token and persist one hashed refresh session."""
    refresh_token = generate_refresh_token()
    refresh_session = RefreshSession(
        user_id=user.id,
        token_hash=hash_refresh_token(refresh_token),
        expires_at=datetime.now(UTC) + timedelta(days=settings.refresh_token_expire_days),
    )
    session.add(refresh_session)
    await session.commit()
    return create_access_token(user.id, user_role_names(user)), refresh_token


async def rotate_refresh_token(
    session: AsyncSession,
    presented_token: str,
) -> tuple[User, str, str]:
    """Rotate a refresh token and revoke its family on reuse."""
    token_hash = hash_refresh_token(presented_token)
    result = await session.execute(
        select(RefreshSession).where(RefreshSession.token_hash == token_hash)
    )
    current = result.scalar_one_or_none()
    now = datetime.now(UTC)
    if current is None:
        raise ValueError("Invalid refresh token")

    if current.is_revoked:
        await session.execute(
            update(RefreshSession)
            .where(RefreshSession.token_family_id == current.token_family_id)
            .values(is_revoked=True, revoked_at=now)
        )
        await session.commit()
        raise ValueError("Refresh token reuse detected")
    if current.expires_at <= now:
        current.is_revoked = True
        current.revoked_at = now
        await session.commit()
        raise ValueError("Refresh token expired")

    user = await load_user_by_id(session, current.user_id)
    if user is None or not user.is_active:
        current.is_revoked = True
        current.revoked_at = now
        await session.commit()
        raise ValueError("Account is inactive")

    claim = await session.execute(
        update(RefreshSession)
        .where(
            RefreshSession.id == current.id,
            RefreshSession.is_revoked.is_(False),
        )
        .values(is_revoked=True, revoked_at=now)
    )
    if claim.rowcount != 1:
        await session.execute(
            update(RefreshSession)
            .where(RefreshSession.token_family_id == current.token_family_id)
            .values(is_revoked=True, revoked_at=now)
        )
        await session.commit()
        raise ValueError("Refresh token reuse detected")

    replacement_token = generate_refresh_token()
    replacement = RefreshSession(
        user_id=user.id,
        token_hash=hash_refresh_token(replacement_token),
        expires_at=now + timedelta(days=settings.refresh_token_expire_days),
        token_family_id=current.token_family_id,
    )
    session.add(replacement)
    await session.flush()
    current.replaced_by_session_id = replacement.id
    await session.commit()
    return user, create_access_token(user.id, user_role_names(user)), replacement_token


async def revoke_refresh_token(
    session: AsyncSession,
    user_id: str,
    presented_token: str | None,
) -> None:
    """Revoke one session or all active sessions for the authenticated user."""
    now = datetime.now(UTC)
    if presented_token:
        result = await session.execute(
            select(RefreshSession).where(
                RefreshSession.user_id == user_id,
                RefreshSession.token_hash == hash_refresh_token(presented_token),
            )
        )
        refresh_session = result.scalar_one_or_none()
        if refresh_session and not refresh_session.is_revoked:
            refresh_session.is_revoked = True
            refresh_session.revoked_at = now
    else:
        await session.execute(
            update(RefreshSession)
            .where(
                RefreshSession.user_id == user_id,
                RefreshSession.is_revoked.is_(False),
            )
            .values(is_revoked=True, revoked_at=now)
        )
    await session.commit()


async def revoke_all_user_sessions(session: AsyncSession, user_id: str) -> None:
    """Revoke every active session after deactivation or credential reset."""
    await session.execute(
        update(RefreshSession)
        .where(
            RefreshSession.user_id == user_id,
            RefreshSession.is_revoked.is_(False),
        )
        .values(is_revoked=True, revoked_at=datetime.now(UTC))
    )
    await session.commit()


async def list_users(session: AsyncSession) -> list[User]:
    """List all users ordered by creation time."""
    result = await session.scalars(
        select(User).options(selectinload(User.roles)).order_by(User.created_at.desc())
    )
    return list(result.all())


async def _load_roles(session: AsyncSession, role_names: list[str]) -> list[Role]:
    unique_names = list(dict.fromkeys(role_names))
    roles = list((await session.scalars(select(Role).where(Role.name.in_(unique_names)))).all())
    found = {role.name for role in roles}
    missing = [name for name in unique_names if name not in found]
    if missing:
        raise ValueError(f"Unknown role(s): {', '.join(missing)}")
    return roles


async def create_user_with_roles(
    session: AsyncSession,
    *,
    email: str,
    password: str,
    display_name: str,
    role_names: list[str],
) -> User:
    """Administrator-only user creation with explicit role assignment."""
    roles = await _load_roles(session, role_names)
    user = User(
        email=email,
        password_hash=hash_password(password),
        display_name=display_name,
        roles=roles,
    )
    session.add(user)
    await session.commit()
    reloaded = await load_user_by_id(session, user.id)
    if reloaded is None:
        raise RuntimeError("Created user could not be reloaded")
    return reloaded


async def update_user_roles(
    session: AsyncSession,
    user_id: str,
    role_names: list[str],
) -> User | None:
    """Replace a user's assigned roles."""
    user = await load_user_by_id(session, user_id)
    if user is None:
        return None
    user.roles = await _load_roles(session, role_names)
    await session.commit()
    return await load_user_by_id(session, user_id)
