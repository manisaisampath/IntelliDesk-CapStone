"""One-time interactive bootstrap for a local administrator account."""

import asyncio
import sys
from getpass import getpass

from sqlalchemy import select
from sqlalchemy.exc import IntegrityError
from sqlalchemy.ext.asyncio import AsyncSession

from .core.database import async_session_factory
from .core.security import hash_password, validate_password
from .models import Role, User, UserRole


class BootstrapAdminError(ValueError):
    """Expected refusal or invalid input during administrator bootstrap."""


def _validate_account_details(email: str, display_name: str, password: str) -> tuple[str, str]:
    normalized_email = email.strip().lower()
    normalized_display_name = display_name.strip()
    if len(normalized_email) < 3 or len(normalized_email) > 255 or "@" not in normalized_email:
        raise BootstrapAdminError("Enter a valid email address.")
    if not normalized_display_name or len(normalized_display_name) > 120:
        raise BootstrapAdminError("Display name must contain 1 to 120 characters.")
    try:
        validate_password(password)
    except ValueError as error:
        raise BootstrapAdminError(str(error)) from None
    return normalized_email, normalized_display_name


async def create_bootstrap_admin(
    session: AsyncSession,
    email: str,
    display_name: str,
    password: str,
) -> User:
    """Create one administrator without changing any existing account."""
    normalized_email, normalized_display_name = _validate_account_details(
        email, display_name, password
    )
    password_hash = hash_password(password)

    async with session.begin():
        existing_admin_id = await session.scalar(
            select(UserRole.user_id)
            .join(Role, Role.id == UserRole.role_id)
            .where(Role.name == "administrator")
            .limit(1)
        )
        if existing_admin_id is not None:
            raise BootstrapAdminError("An administrator already exists; no account was changed.")

        role = await session.scalar(select(Role).where(Role.name == "administrator"))
        if role is None:
            raise BootstrapAdminError(
                "The seeded administrator role is missing; apply the database migrations first."
            )

        existing_user_id = await session.scalar(
            select(User.id).where(User.email == normalized_email)
        )
        if existing_user_id is not None:
            raise BootstrapAdminError("That email is already in use; no account was changed.")

        user = User(
            email=normalized_email,
            display_name=normalized_display_name,
            password_hash=password_hash,
        )
        user.role_assignments.append(UserRole(role=role))
        session.add(user)
        await session.flush()

    return user


async def main() -> int:
    """Prompt for account details and run the bootstrap against the configured database."""
    try:
        email = input("Email: ")
        display_name = input("Display name: ")
        password = getpass("Password: ")
        confirmation = getpass("Confirm password: ")
        if password != confirmation:
            raise BootstrapAdminError("Passwords do not match.")

        async with async_session_factory() as session:
            user = await create_bootstrap_admin(session, email, display_name, password)
    except BootstrapAdminError as error:
        print(f"Administrator bootstrap failed: {error}", file=sys.stderr)
        return 1
    except IntegrityError:
        print(
            "Administrator bootstrap failed because the account conflicts with existing data.",
            file=sys.stderr,
        )
        return 1

    print(f"Created administrator account for {user.email}.")
    return 0


if __name__ == "__main__":
    raise SystemExit(asyncio.run(main()))
