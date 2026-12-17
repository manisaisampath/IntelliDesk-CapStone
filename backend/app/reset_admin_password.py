"""One-time interactive reset for an existing administrator password."""

import asyncio
import sys
from getpass import getpass

from sqlalchemy import select, update
from sqlalchemy.ext.asyncio import AsyncSession

from .core.database import async_session_factory
from .core.security import hash_password, validate_password
from .models import Role, User, UserRole


class AdminPasswordResetError(ValueError):
    """Expected refusal or invalid input during administrator password reset."""


async def list_administrator_emails(session: AsyncSession) -> list[str]:
    """Find administrator email addresses from persisted role assignments."""
    result = await session.scalars(
        select(User.email)
        .join(UserRole, UserRole.user_id == User.id)
        .join(Role, Role.id == UserRole.role_id)
        .where(Role.name == "administrator")
        .order_by(User.email)
    )
    return list(result.all())


async def reset_admin_password(
    session: AsyncSession,
    email: str,
    new_password: str,
) -> str:
    """Change only the password hash for the specified existing administrator."""
    normalized_email = email.strip().lower()
    if not normalized_email:
        raise AdminPasswordResetError("An administrator email is required.")

    try:
        validate_password(new_password)
    except ValueError as error:
        raise AdminPasswordResetError(str(error)) from None

    async with session.begin():
        admin_id = await session.scalar(
            select(User.id)
            .join(UserRole, UserRole.user_id == User.id)
            .join(Role, Role.id == UserRole.role_id)
            .where(User.email == normalized_email, Role.name == "administrator")
        )
        if admin_id is None:
            raise AdminPasswordResetError(
                "No administrator with that email exists; no data was changed."
            )

        updated = await session.execute(
            update(User)
            .where(User.id == admin_id)
            .values(
                password_hash=hash_password(new_password),
                updated_at=User.updated_at,
            )
        )
        if updated.rowcount != 1:
            raise AdminPasswordResetError(
                "The administrator account could not be updated; no data was changed."
            )

    return normalized_email


async def main() -> int:
    """Discover the existing administrator and interactively replace its password."""
    try:
        async with async_session_factory() as session:
            administrator_emails = await list_administrator_emails(session)

        if not administrator_emails:
            raise AdminPasswordResetError("No administrator account exists; no data was changed.")

        if len(administrator_emails) == 1:
            email = administrator_emails[0]
            print(f"Administrator found in database: {email}")
        else:
            print("Administrator accounts found in the database:")
            for administrator_email in administrator_emails:
                print(f"  {administrator_email}")
            email = input("Administrator email to reset: ").strip().lower()
            if email not in administrator_emails:
                raise AdminPasswordResetError(
                    "Select an email from the listed administrator accounts; no data was changed."
                )

        new_password = getpass("New password: ")
        confirmation = getpass("Confirm new password: ")
        if new_password != confirmation:
            raise AdminPasswordResetError("Passwords do not match; no data was changed.")

        async with async_session_factory() as session:
            updated_email = await reset_admin_password(session, email, new_password)
    except AdminPasswordResetError as error:
        print(f"Administrator password reset failed: {error}", file=sys.stderr)
        return 1

    print(f"Administrator password updated for {updated_email}.")
    return 0


if __name__ == "__main__":
    raise SystemExit(asyncio.run(main()))
