"""Identity and refresh-session SQLAlchemy models."""

from __future__ import annotations

from datetime import UTC, datetime
from typing import TYPE_CHECKING, Any
from uuid import uuid4

from sqlalchemy import (
    Boolean,
    CheckConstraint,
    ForeignKey,
    Integer,
    String,
    UniqueConstraint,
)
from sqlalchemy.orm import Mapped, mapped_column, relationship, validates
from sqlalchemy.types import TypeDecorator

from ..core.base import Base

if TYPE_CHECKING:
    from .tickets import Ticket, TicketAudit, TicketMessage


class UTCDateTime(TypeDecorator[datetime]):
    """Store timezone-aware UTC datetimes as normalized ISO-8601 text."""

    impl = String(32)
    cache_ok = True

    def process_bind_param(
        self,
        value: datetime | None,
        dialect: Any,
    ) -> str | None:
        del dialect
        if value is None:
            return None
        if value.tzinfo is None:
            raise ValueError("Datetime values must include timezone information")
        return value.astimezone(UTC).isoformat().replace("+00:00", "Z")

    def process_result_value(
        self,
        value: str | None,
        dialect: Any,
    ) -> datetime | None:
        del dialect
        if value is None:
            return None
        return datetime.fromisoformat(value.replace("Z", "+00:00"))


def new_uuid() -> str:
    """Generate an application-side UUID stored as SQLite TEXT."""
    return str(uuid4())


def utc_now() -> datetime:
    """Return the current timezone-aware UTC timestamp."""
    return datetime.now(UTC)


CANONICAL_ROLE_SEEDS: tuple[tuple[int, str], ...] = (
    (1, "customer"),
    (2, "support_agent"),
    (3, "support_manager"),
    (4, "administrator"),
    (5, "evaluator"),
)


class User(Base):
    """Application identity with local-password authentication data."""

    __tablename__ = "users"
    __table_args__ = (
        CheckConstraint("length(trim(email)) > 0", name="ck_users_email_nonempty"),
        CheckConstraint(
            "length(trim(display_name)) > 0",
            name="ck_users_display_name_nonempty",
        ),
    )

    id: Mapped[str] = mapped_column(String(36), primary_key=True, default=new_uuid)
    email: Mapped[str] = mapped_column(String(255), unique=True, nullable=False)
    password_hash: Mapped[str] = mapped_column(String(255), nullable=False)
    display_name: Mapped[str] = mapped_column(String(120), nullable=False)
    is_active: Mapped[bool] = mapped_column(Boolean, nullable=False, default=True)
    created_at: Mapped[datetime] = mapped_column(UTCDateTime(), nullable=False, default=utc_now)
    updated_at: Mapped[datetime] = mapped_column(
        UTCDateTime(), nullable=False, default=utc_now, onupdate=utc_now
    )

    roles: Mapped[list[Role]] = relationship(
        secondary="user_roles",
        primaryjoin=lambda: User.id == UserRole.user_id,
        secondaryjoin=lambda: Role.id == UserRole.role_id,
        back_populates="users",
        viewonly=True,
    )
    role_assignments: Mapped[list[UserRole]] = relationship(
        foreign_keys="UserRole.user_id",
        back_populates="user",
    )
    grants_made: Mapped[list[UserRole]] = relationship(
        foreign_keys="UserRole.granted_by",
        back_populates="granted_by_user",
    )
    refresh_sessions: Mapped[list[RefreshSession]] = relationship(
        back_populates="user",
        cascade="save-update, merge",
    )
    created_tickets: Mapped[list[Ticket]] = relationship(
        "Ticket",
        foreign_keys="Ticket.customer_id",
        back_populates="customer",
    )
    assigned_tickets: Mapped[list[Ticket]] = relationship(
        "Ticket",
        foreign_keys="Ticket.assigned_agent_id",
        back_populates="assigned_agent",
    )
    ticket_messages: Mapped[list[TicketMessage]] = relationship(
        "TicketMessage",
        back_populates="author",
    )
    ticket_audits: Mapped[list[TicketAudit]] = relationship(
        "TicketAudit",
        back_populates="actor",
    )

    @validates("email")
    def normalize_email(self, _: str, value: str) -> str:
        """Normalize login email values before persistence."""
        return value.strip().lower()


class Role(Base):
    """One of the five canonical IntelliDesk roles."""

    __tablename__ = "roles"
    __table_args__ = (
        UniqueConstraint("name", name="uq_roles_name"),
        CheckConstraint(
            "name IN ("
            "'customer', 'support_agent', 'support_manager', 'administrator', 'evaluator'"
            ")",
            name="ck_roles_canonical_name",
        ),
    )

    id: Mapped[int] = mapped_column(Integer, primary_key=True, autoincrement=False)
    name: Mapped[str] = mapped_column(String(40), nullable=False)
    description: Mapped[str | None] = mapped_column(String(255), nullable=True)

    users: Mapped[list[User]] = relationship(
        secondary="user_roles",
        primaryjoin=lambda: Role.id == UserRole.role_id,
        secondaryjoin=lambda: User.id == UserRole.user_id,
        back_populates="roles",
        viewonly=True,
    )
    user_assignments: Mapped[list[UserRole]] = relationship(
        back_populates="role",
    )


class UserRole(Base):
    """Role assignment metadata, including who granted the role."""

    __tablename__ = "user_roles"
    user_id: Mapped[str] = mapped_column(
        String(36),
        ForeignKey("users.id", ondelete="RESTRICT"),
        primary_key=True,
    )
    role_id: Mapped[int] = mapped_column(
        Integer,
        ForeignKey("roles.id", ondelete="RESTRICT"),
        primary_key=True,
    )
    granted_by: Mapped[str | None] = mapped_column(
        String(36),
        ForeignKey("users.id", ondelete="RESTRICT"),
        nullable=True,
    )
    granted_at: Mapped[datetime] = mapped_column(UTCDateTime(), nullable=False, default=utc_now)

    user: Mapped[User] = relationship(
        foreign_keys=[user_id],
        back_populates="role_assignments",
    )
    role: Mapped[Role] = relationship(back_populates="user_assignments")
    granted_by_user: Mapped[User | None] = relationship(
        foreign_keys=[granted_by],
        back_populates="grants_made",
    )


class RefreshSession(Base):
    """Hashed refresh-token session with rotation and revocation metadata."""

    __tablename__ = "refresh_sessions"
    __table_args__ = (
        UniqueConstraint("token_hash", name="uq_refresh_sessions_token_hash"),
        CheckConstraint(
            "expires_at > created_at",
            name="ck_refresh_sessions_expiry_after_creation",
        ),
        CheckConstraint(
            "length(token_hash) = 64",
            name="ck_refresh_sessions_sha256_hash_length",
        ),
        CheckConstraint(
            "(is_revoked = 0 AND revoked_at IS NULL) OR "
            "(is_revoked = 1 AND revoked_at IS NOT NULL)",
            name="ck_refresh_sessions_revocation_consistency",
        ),
    )

    id: Mapped[str] = mapped_column(String(36), primary_key=True, default=new_uuid)
    user_id: Mapped[str] = mapped_column(
        String(36),
        ForeignKey("users.id", ondelete="RESTRICT"),
        nullable=False,
        index=True,
    )
    token_hash: Mapped[str] = mapped_column(String(64), nullable=False)
    is_revoked: Mapped[bool] = mapped_column(Boolean, nullable=False, default=False)
    created_at: Mapped[datetime] = mapped_column(UTCDateTime(), nullable=False, default=utc_now)
    expires_at: Mapped[datetime] = mapped_column(UTCDateTime(), nullable=False)
    revoked_at: Mapped[datetime | None] = mapped_column(UTCDateTime(), nullable=True)
    replaced_by_session_id: Mapped[str | None] = mapped_column(
        String(36),
        ForeignKey("refresh_sessions.id", ondelete="RESTRICT"),
        nullable=True,
    )
    token_family_id: Mapped[str] = mapped_column(
        String(36), nullable=False, default=new_uuid, index=True
    )

    user: Mapped[User] = relationship(back_populates="refresh_sessions")
    replaced_by: Mapped[RefreshSession | None] = relationship(
        remote_side=[id],
        back_populates="replaced_session",
        foreign_keys=[replaced_by_session_id],
    )
    replaced_session: Mapped[RefreshSession | None] = relationship(
        back_populates="replaced_by",
        foreign_keys=[replaced_by_session_id],
        uselist=False,
    )


user_roles = UserRole.__table__
