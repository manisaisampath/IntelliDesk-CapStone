"""SQLAlchemy models for IntelliDesk."""

from .ai import AIPrediction, KnowledgeChunk, KnowledgeSource
from .approvals import AssignmentApproval
from .identity import (
    CANONICAL_ROLE_SEEDS,
    RefreshSession,
    Role,
    User,
    UserRole,
    user_roles,
)
from .tickets import (
    MESSAGE_VISIBILITIES,
    TICKET_PRIORITIES,
    TICKET_SENTIMENTS,
    TICKET_STATUSES,
    Ticket,
    TicketAudit,
    TicketMessage,
)

__all__ = [
    "CANONICAL_ROLE_SEEDS",
    "RefreshSession",
    "Role",
    "User",
    "UserRole",
    "user_roles",
    "MESSAGE_VISIBILITIES",
    "TICKET_PRIORITIES",
    "TICKET_SENTIMENTS",
    "TICKET_STATUSES",
    "Ticket",
    "TicketAudit",
    "TicketMessage",
    "AIPrediction",
    "KnowledgeChunk",
    "KnowledgeSource",
    "AssignmentApproval",
]
