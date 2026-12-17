"""Core ticket, conversation, and audit SQLAlchemy models."""

from __future__ import annotations

from datetime import datetime
from typing import TYPE_CHECKING

from sqlalchemy import (
    JSON,
    CheckConstraint,
    ForeignKey,
    Index,
    Integer,
    String,
    Text,
)
from sqlalchemy.orm import Mapped, mapped_column, relationship

from ..core.base import Base
from .identity import UTCDateTime, new_uuid, utc_now

if TYPE_CHECKING:
    from .identity import User

TICKET_STATUSES = ("open", "in_progress", "waiting_for_customer", "resolved", "closed")
TICKET_PRIORITIES = ("low", "medium", "high", "critical")
TICKET_SENTIMENTS = ("positive", "neutral", "negative")
MESSAGE_VISIBILITIES = ("customer_visible", "internal")


class Ticket(Base):
    """Support ticket owned by a customer and optionally assigned to an agent."""

    __tablename__ = "tickets"
    __table_args__ = (
        CheckConstraint("length(trim(subject)) > 0", name="ck_tickets_subject_nonempty"),
        CheckConstraint(
            "length(trim(description)) > 0",
            name="ck_tickets_description_nonempty",
        ),
        CheckConstraint(
            "status IN ('open', 'in_progress', 'waiting_for_customer', 'resolved', 'closed')",
            name="ck_tickets_status",
        ),
        CheckConstraint(
            "priority IN ('low', 'medium', 'high', 'critical')",
            name="ck_tickets_priority",
        ),
        CheckConstraint(
            "sentiment IS NULL OR sentiment IN ('positive', 'neutral', 'negative')",
            name="ck_tickets_sentiment",
        ),
        CheckConstraint(
            "(status NOT IN ('resolved', 'closed') OR resolved_at IS NOT NULL)",
            name="ck_tickets_resolved_timestamp",
        ),
        CheckConstraint(
            "(status != 'closed' OR closed_at IS NOT NULL)",
            name="ck_tickets_closed_timestamp",
        ),
        Index("ix_tickets_customer_created", "customer_id", "created_at"),
        Index(
            "ix_tickets_assignee_status_updated",
            "assigned_agent_id",
            "status",
            "updated_at",
        ),
        Index("ix_tickets_status_priority_created", "status", "priority", "created_at"),
    )

    id: Mapped[str] = mapped_column(String(36), primary_key=True, default=new_uuid)
    ticket_number: Mapped[int] = mapped_column(Integer, nullable=False, unique=True, index=True)
    customer_id: Mapped[str] = mapped_column(
        String(36),
        ForeignKey("users.id", ondelete="RESTRICT"),
        nullable=False,
    )
    assigned_agent_id: Mapped[str | None] = mapped_column(
        String(36),
        ForeignKey("users.id", ondelete="RESTRICT"),
        nullable=True,
    )
    subject: Mapped[str] = mapped_column(String(200), nullable=False)
    description: Mapped[str] = mapped_column(Text, nullable=False)
    category: Mapped[str | None] = mapped_column(String(80), nullable=True)
    priority: Mapped[str] = mapped_column(String(20), nullable=False, default="medium")
    status: Mapped[str] = mapped_column(String(30), nullable=False, default="open")
    sentiment: Mapped[str | None] = mapped_column(String(20), nullable=True)
    created_at: Mapped[datetime] = mapped_column(UTCDateTime(), nullable=False, default=utc_now)
    updated_at: Mapped[datetime] = mapped_column(
        UTCDateTime(), nullable=False, default=utc_now, onupdate=utc_now
    )
    resolved_at: Mapped[datetime | None] = mapped_column(UTCDateTime(), nullable=True)
    closed_at: Mapped[datetime | None] = mapped_column(UTCDateTime(), nullable=True)

    customer: Mapped[User] = relationship(
        "User",
        foreign_keys=[customer_id],
        back_populates="created_tickets",
    )
    assigned_agent: Mapped[User | None] = relationship(
        "User",
        foreign_keys=[assigned_agent_id],
        back_populates="assigned_tickets",
    )
    messages: Mapped[list[TicketMessage]] = relationship(
        back_populates="ticket",
        order_by="TicketMessage.created_at",
    )
    audit_events: Mapped[list[TicketAudit]] = relationship(
        back_populates="ticket",
        order_by="TicketAudit.created_at",
    )


class TicketMessage(Base):
    """Customer-visible message or staff-only internal note."""

    __tablename__ = "ticket_messages"
    __table_args__ = (
        CheckConstraint("length(trim(body)) > 0", name="ck_ticket_messages_body_nonempty"),
        CheckConstraint(
            "visibility IN ('customer_visible', 'internal')",
            name="ck_ticket_messages_visibility",
        ),
        Index("ix_ticket_messages_ticket_created", "ticket_id", "created_at"),
        Index(
            "ix_ticket_messages_ticket_visibility_created",
            "ticket_id",
            "visibility",
            "created_at",
        ),
    )

    id: Mapped[str] = mapped_column(String(36), primary_key=True, default=new_uuid)
    ticket_id: Mapped[str] = mapped_column(
        String(36),
        ForeignKey("tickets.id", ondelete="RESTRICT"),
        nullable=False,
    )
    author_id: Mapped[str] = mapped_column(
        String(36),
        ForeignKey("users.id", ondelete="RESTRICT"),
        nullable=False,
    )
    body: Mapped[str] = mapped_column(Text, nullable=False)
    visibility: Mapped[str] = mapped_column(String(20), nullable=False)
    created_at: Mapped[datetime] = mapped_column(UTCDateTime(), nullable=False, default=utc_now)
    updated_at: Mapped[datetime] = mapped_column(
        UTCDateTime(), nullable=False, default=utc_now, onupdate=utc_now
    )
    edited_at: Mapped[datetime | None] = mapped_column(UTCDateTime(), nullable=True)

    ticket: Mapped[Ticket] = relationship(back_populates="messages")
    author: Mapped[User] = relationship("User", back_populates="ticket_messages")


class TicketAudit(Base):
    """Append-oriented audit record for ticket changes."""

    __tablename__ = "audit_events"
    __table_args__ = (
        Index("ix_audit_events_ticket_created", "ticket_id", "created_at"),
        Index("ix_audit_events_actor_created", "actor_user_id", "created_at"),
        Index("ix_audit_events_entity_created", "entity_type", "entity_id", "created_at"),
    )

    id: Mapped[str] = mapped_column(String(36), primary_key=True, default=new_uuid)
    actor_user_id: Mapped[str | None] = mapped_column(
        String(36),
        ForeignKey("users.id", ondelete="RESTRICT"),
        nullable=True,
    )
    event_type: Mapped[str] = mapped_column(String(100), nullable=False)
    entity_type: Mapped[str] = mapped_column(String(50), nullable=False, default="ticket")
    entity_id: Mapped[str | None] = mapped_column(String(36), nullable=True)
    ticket_id: Mapped[str | None] = mapped_column(
        String(36),
        ForeignKey("tickets.id", ondelete="RESTRICT"),
        nullable=True,
    )
    outcome: Mapped[str] = mapped_column(String(30), nullable=False, default="success")
    field_changed: Mapped[str | None] = mapped_column(String(80), nullable=True)
    previous_value: Mapped[str | None] = mapped_column(Text, nullable=True)
    new_value: Mapped[str | None] = mapped_column(Text, nullable=True)
    details: Mapped[dict | None] = mapped_column(JSON, nullable=True)
    request_id: Mapped[str | None] = mapped_column(String(120), nullable=True)
    created_at: Mapped[datetime] = mapped_column(UTCDateTime(), nullable=False, default=utc_now)

    ticket: Mapped[Ticket | None] = relationship(back_populates="audit_events")
    actor: Mapped[User | None] = relationship("User", back_populates="ticket_audits")
