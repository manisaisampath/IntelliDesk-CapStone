"""Authentication API routes."""

from fastapi import APIRouter, Depends, HTTPException, status
from sqlalchemy.exc import IntegrityError
from sqlalchemy.ext.asyncio import AsyncSession

from ..core.config import settings
from ..core.database import get_db_session
from ..core.security import verify_password
from ..schemas.auth import (
    LoginRequest,
    LogoutRequest,
    RefreshRequest,
    RegisterRequest,
    TokenResponse,
    UserResponse,
)
from ..services.auth import (
    issue_tokens,
    load_user_by_email,
    register_customer,
    revoke_refresh_token,
    rotate_refresh_token,
    user_role_names,
)
from .deps import get_current_user

router = APIRouter(prefix="/auth", tags=["authentication"])


def user_response(user) -> UserResponse:
    """Build a response without exposing credentials or token hashes."""
    return UserResponse(
        id=user.id,
        email=user.email,
        display_name=user.display_name,
        is_active=user.is_active,
        roles=user_role_names(user),
    )


@router.post("/register", response_model=UserResponse, status_code=status.HTTP_201_CREATED)
async def register(
    request: RegisterRequest,
    session: AsyncSession = Depends(get_db_session),
) -> UserResponse:
    """Register a customer account with no caller-selected role."""
    try:
        user = await register_customer(
            session,
            request.email,
            request.password,
            request.display_name,
        )
    except IntegrityError:
        raise HTTPException(
            status_code=status.HTTP_409_CONFLICT,
            detail="Email already registered",
        ) from None
    return user_response(user)


@router.post("/login", response_model=TokenResponse)
async def login(
    request: LoginRequest,
    session: AsyncSession = Depends(get_db_session),
) -> TokenResponse:
    """Authenticate credentials and issue access and refresh tokens."""
    user = await load_user_by_email(session, request.email)
    if (
        user is None
        or not user.is_active
        or not verify_password(request.password, user.password_hash)
    ):
        raise HTTPException(status_code=status.HTTP_401_UNAUTHORIZED, detail="Invalid credentials")
    access_token, refresh_token = await issue_tokens(session, user)
    return TokenResponse(
        access_token=access_token,
        refresh_token=refresh_token,
        expires_in=settings.access_token_expire_minutes * 60,
    )


@router.post("/refresh", response_model=TokenResponse)
async def refresh(
    request: RefreshRequest,
    session: AsyncSession = Depends(get_db_session),
) -> TokenResponse:
    """Rotate a valid refresh token."""
    try:
        user, access_token, refresh_token = await rotate_refresh_token(
            session, request.refresh_token
        )
    except ValueError as error:
        raise HTTPException(status_code=status.HTTP_401_UNAUTHORIZED, detail=str(error)) from None
    return TokenResponse(
        access_token=access_token,
        refresh_token=refresh_token,
        expires_in=settings.access_token_expire_minutes * 60,
    )


@router.post("/logout", status_code=status.HTTP_204_NO_CONTENT)
async def logout(
    request: LogoutRequest | None = None,
    user=Depends(get_current_user),
    session: AsyncSession = Depends(get_db_session),
) -> None:
    """Revoke one presented session or all sessions for the current user."""
    await revoke_refresh_token(session, user.id, request.refresh_token if request else None)


@router.get("/me", response_model=UserResponse)
async def me(user=Depends(get_current_user)) -> UserResponse:
    """Return the current user and trusted role assignments."""
    return user_response(user)
