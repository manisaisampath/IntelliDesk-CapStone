"""Administrator-only user management endpoints."""

from fastapi import APIRouter, Depends, HTTPException, status
from sqlalchemy.exc import IntegrityError
from sqlalchemy.ext.asyncio import AsyncSession

from ..core.database import get_db_session
from ..models import User
from ..schemas.auth import AdminCreateUserRequest, AdminUpdateUserRolesRequest, UserResponse
from ..services.auth import (
    create_user_with_roles,
    list_users,
    update_user_roles,
    user_role_names,
)
from .deps import require_roles

router = APIRouter(prefix="/users", tags=["user management"])
admin_only = require_roles("administrator")


def _to_user_response(user: User) -> UserResponse:
    return UserResponse(
        id=user.id,
        email=user.email,
        display_name=user.display_name,
        is_active=user.is_active,
        roles=user_role_names(user),
    )


@router.get("", response_model=list[UserResponse])
async def get_users(
    _: User = Depends(admin_only),
    session: AsyncSession = Depends(get_db_session),
) -> list[UserResponse]:
    users = await list_users(session)
    return [_to_user_response(user) for user in users]


@router.post("", response_model=UserResponse, status_code=status.HTTP_201_CREATED)
async def create_user(
    request: AdminCreateUserRequest,
    _: User = Depends(admin_only),
    session: AsyncSession = Depends(get_db_session),
) -> UserResponse:
    try:
        user = await create_user_with_roles(
            session,
            email=request.email,
            password=request.password,
            display_name=request.display_name,
            role_names=list(request.roles),
        )
    except IntegrityError as error:
        await session.rollback()
        raise HTTPException(
            status_code=status.HTTP_409_CONFLICT,
            detail="Email already registered",
        ) from error
    except ValueError as error:
        await session.rollback()
        raise HTTPException(
            status_code=status.HTTP_400_BAD_REQUEST,
            detail=str(error),
        ) from error
    return _to_user_response(user)


@router.patch("/{user_id}/roles", response_model=UserResponse)
async def assign_user_roles(
    user_id: str,
    request: AdminUpdateUserRolesRequest,
    _: User = Depends(admin_only),
    session: AsyncSession = Depends(get_db_session),
) -> UserResponse:
    try:
        user = await update_user_roles(session, user_id, list(request.roles))
    except ValueError as error:
        await session.rollback()
        raise HTTPException(
            status_code=status.HTTP_400_BAD_REQUEST,
            detail=str(error),
        ) from error
    if user is None:
        raise HTTPException(status_code=status.HTTP_404_NOT_FOUND, detail="User not found")
    return _to_user_response(user)
