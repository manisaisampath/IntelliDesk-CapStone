"""Password, JWT, and refresh-token security helpers."""

import secrets
from datetime import UTC, datetime, timedelta
from hashlib import sha256
from typing import Any

import jwt
from pwdlib import PasswordHash

from .config import settings

password_hasher = PasswordHash.recommended()


def validate_password(password: str) -> None:
    """Validate password input before hashing or verification."""
    if not isinstance(password, str) or not password:
        raise ValueError("Password is required")
    if len(password) < 8:
        raise ValueError("Password must contain at least 8 characters")
    if len(password) > 128:
        raise ValueError("Password must contain at most 128 characters")


def hash_password(password: str) -> str:
    """Return an Argon2 password hash."""
    validate_password(password)
    return password_hasher.hash(password)


def verify_password(password: str, password_hash: str) -> bool:
    """Verify a password without exposing hash or credential details."""
    if not password or not password_hash:
        return False
    try:
        return password_hasher.verify(password, password_hash)
    except (ValueError, TypeError):
        return False


def create_access_token(subject: str, roles: list[str]) -> str:
    """Create a short-lived signed JWT access token."""
    now = datetime.now(UTC)
    expires = now + timedelta(minutes=settings.access_token_expire_minutes)
    payload: dict[str, Any] = {
        "sub": subject,
        "roles": roles,
        "type": "access",
        "iat": now,
        "exp": expires,
    }
    return jwt.encode(payload, settings.jwt_secret_key, algorithm=settings.jwt_algorithm)


def decode_access_token(token: str) -> dict[str, Any]:
    """Decode and validate a signed access token."""
    payload = jwt.decode(
        token,
        settings.jwt_secret_key,
        algorithms=[settings.jwt_algorithm],
        options={"require": ["sub", "type", "exp", "iat"]},
    )
    if payload.get("type") != "access" or not payload.get("sub"):
        raise jwt.InvalidTokenError("Invalid access token")
    return payload


def generate_refresh_token() -> str:
    """Generate a high-entropy refresh token for one-time presentation."""
    return secrets.token_urlsafe(64)


def hash_refresh_token(token: str) -> str:
    """Return the SHA-256 hex digest persisted for a refresh token."""
    return sha256(token.encode("utf-8")).hexdigest()
