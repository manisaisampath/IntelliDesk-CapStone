"""Authorization-aware ticket workflow services."""

from __future__ import annotations

from datetime import UTC, datetime

from fastapi import HTTPException, status
from sqlalchemy import String, cast, func, or_, select
from sqlalchemy.ext.asyncio import AsyncSession
from sqlalchemy.orm import selectinload

from ..models import (
    TICKET_PRIORITIES,
    TICKET_STATUSES,
    Ticket,
    TicketAudit,
    TicketMessage,
    User,
)
from .auth import user_role_names

TRANSITIONS: dict[str, set[str]] = {
    "open": {"in_progress"},
    "in_progress": {"open", "waiting_for_customer", "resolved"},
    "waiting_for_customer": {"in_progress", "resolved"},
    "resolved": {"closed", "open"},
    "closed": {"open"},
}


def role_set(user: User) -> set[str]:
    """Return trusted roles for authorization decisions."""
    return set(user_role_names(user))


def is_staff(user: User) -> bool:
    """Return whether a user has a ticket-support role."""
    return bool(role_set(user) & {"support_agent", "support_manager", "administrator"})


def can_view_ticket(user: User, ticket: Ticket) -> bool:
    """Apply resource-level ticket visibility rules."""
    roles = role_set(user)
    if "customer" in roles and ticket.customer_id == user.id:
        return True
    if roles & {"support_manager", "administrator"}:
        return True
    return "support_agent" in roles and ticket.assigned_agent_id == user.id


def require_ticket_access(user: User, ticket: Ticket) -> None:
    """Raise a consistent authorization error when a ticket is not visible."""
    if not can_view_ticket(user, ticket):
        raise HTTPException(status_code=status.HTTP_404_NOT_FOUND, detail="Ticket not found")


async def load_ticket(session: AsyncSession, ticket_id: str) -> Ticket:
    """Load a ticket or return a non-disclosing not-found error."""
    ticket = await session.scalar(select(Ticket).where(Ticket.id == ticket_id))
    if ticket is None:
        raise HTTPException(status_code=status.HTTP_404_NOT_FOUND, detail="Ticket not found")
    return ticket


async def next_ticket_number(session: AsyncSession) -> int:
    """Allocate the next human-readable ticket number for the local SQLite pilot."""
    current = await session.scalar(select(func.max(Ticket.ticket_number)))
    return max(10000, current or 10000) + 1


def add_audit(
    session: AsyncSession,
    *,
    actor: User | None,
    ticket: Ticket | None,
    event_type: str,
    field_changed: str | None = None,
    previous_value: str | None = None,
    new_value: str | None = None,
    details: dict | None = None,
) -> TicketAudit:
    """Stage an append-only audit record in the current transaction."""
    audit = TicketAudit(
        actor_user_id=actor.id if actor else None,
        ticket_id=ticket.id if ticket else None,
        entity_id=ticket.id if ticket else None,
        event_type=event_type,
        field_changed=field_changed,
        previous_value=previous_value,
        new_value=new_value,
        details=details,
    )
    session.add(audit)
    return audit


async def create_ticket(
    session: AsyncSession,
    user: User,
    subject: str,
    description: str,
) -> Ticket:
    """Create a ticket owned by the authenticated user."""
    if "evaluator" in role_set(user) and not is_staff(user):
        raise HTTPException(
            status_code=status.HTTP_403_FORBIDDEN,
            detail="Ticket creation is not permitted",
        )
    ticket = Ticket(
        ticket_number=await next_ticket_number(session),
        customer_id=user.id,
        subject=subject.strip(),
        description=description.strip(),
    )
    session.add(ticket)
    await session.flush()
    add_audit(session, actor=user, ticket=ticket, event_type="ticket_created")
    await session.commit()
    await session.refresh(ticket)
    return ticket


async def list_tickets(
    session: AsyncSession,
    user: User,
    *,
    status_filter: str | None,
    priority: str | None,
    category: str | None,
    assigned_to_me: bool,
    assigned_agent_id: str | None,
    customer_id: str | None,
    search: str | None,
    page: int,
    page_size: int,
    sort_by: str,
    sort_order: str,
) -> tuple[list[Ticket], int]:
    """List tickets after applying authorization scope and safe filters."""
    roles = role_set(user)
    query = select(Ticket)
    count_query = select(func.count()).select_from(Ticket)
    if "customer" in roles and not roles & {"support_agent", "support_manager", "administrator"}:
        scope = Ticket.customer_id == user.id
    elif "support_agent" in roles and not roles & {"support_manager", "administrator"}:
        scope = Ticket.assigned_agent_id == user.id
    elif roles & {"support_manager", "administrator"}:
        scope = True
    else:
        scope = False
    filters = []
    if scope is not True:
        filters.append(scope)
    if status_filter:
        filters.append(Ticket.status == status_filter)
    if priority:
        filters.append(Ticket.priority == priority)
    if category:
        filters.append(Ticket.category == category)
    if assigned_to_me:
        filters.append(Ticket.assigned_agent_id == user.id)
    if assigned_agent_id:
        if not roles & {"support_manager", "administrator"}:
            raise HTTPException(
                status_code=status.HTTP_403_FORBIDDEN,
                detail="Assignee filter is not permitted",
            )
        filters.append(Ticket.assigned_agent_id == assigned_agent_id)
    if customer_id:
        if not roles & {"support_manager", "administrator"}:
            raise HTTPException(
                status_code=status.HTTP_403_FORBIDDEN,
                detail="Customer filter is not permitted",
            )
        filters.append(Ticket.customer_id == customer_id)
    if search:
        term = f"%{search.strip().lower()}%"
        filters.append(
            or_(
                func.lower(Ticket.subject).like(term),
                cast(Ticket.ticket_number, String).like(f"%{search.strip()}%"),
            )
        )
    if filters:
        query = query.where(*filters)
        count_query = count_query.where(*filters)
    total = int(await session.scalar(count_query) or 0)
    sort_columns = {
        "created_at": Ticket.created_at,
        "updated_at": Ticket.updated_at,
        "priority": Ticket.priority,
        "ticket_number": Ticket.ticket_number,
    }
    column = sort_columns[sort_by]
    query = query.order_by(column.desc() if sort_order == "desc" else column.asc())
    query = query.offset((page - 1) * page_size).limit(page_size)
    return list((await session.scalars(query)).all()), total


async def get_ticket_messages(
    session: AsyncSession,
    user: User,
    ticket: Ticket,
) -> list[TicketMessage]:
    """Return only messages visible to the authenticated user."""
    require_ticket_access(user, ticket)
    query = select(TicketMessage).where(TicketMessage.ticket_id == ticket.id)
    if "support_agent" not in role_set(user) and not role_set(user) & {
        "support_manager",
        "administrator",
    }:
        query = query.where(TicketMessage.visibility == "customer_visible")
    return list((await session.scalars(query.order_by(TicketMessage.created_at))).all())


async def update_ticket(
    session: AsyncSession,
    user: User,
    ticket: Ticket,
    *,
    subject: str | None,
    description: str | None,
    category: str | None,
    priority: str | None,
) -> Ticket:
    """Update fields permitted by the caller's role."""
    require_ticket_access(user, ticket)
    staff = is_staff(user)
    if not staff and (category is not None or priority is not None):
        raise HTTPException(
            status_code=status.HTTP_403_FORBIDDEN,
            detail="Field update is not permitted",
        )
    changes = (
        ("subject", subject.strip() if subject is not None else None),
        ("description", description.strip() if description is not None else None),
        ("category", category.strip() if category is not None else None),
        ("priority", priority),
    )
    for field, value in changes:
        if value is None:
            continue
        if field == "priority" and value not in TICKET_PRIORITIES:
            raise HTTPException(
                status_code=status.HTTP_422_UNPROCESSABLE_ENTITY,
                detail="Invalid priority",
            )
        previous = getattr(ticket, field)
        if previous != value:
            setattr(ticket, field, value)
            add_audit(
                session,
                actor=user,
                ticket=ticket,
                event_type="ticket_updated",
                field_changed=field,
                previous_value=str(previous) if previous is not None else None,
                new_value=str(value),
            )
    await session.commit()
    await session.refresh(ticket)
    return ticket


async def assign_ticket(
    session: AsyncSession,
    user: User,
    ticket: Ticket,
    assignee_id: str | None,
) -> Ticket:
    """Assign or unassign a ticket through the manager-controlled workflow."""
    require_ticket_access(user, ticket)
    if not role_set(user) & {"support_manager", "administrator"}:
        raise HTTPException(
            status_code=status.HTTP_403_FORBIDDEN,
            detail="Assignment is not permitted",
        )
    assignee = None
    if assignee_id is not None:
        assignee = await session.scalar(
            select(User).options(selectinload(User.roles)).where(User.id == assignee_id)
        )
        if assignee is None or not assignee.is_active or "support_agent" not in role_set(assignee):
            raise HTTPException(
                status_code=status.HTTP_422_UNPROCESSABLE_ENTITY,
                detail="Invalid support agent",
            )
    previous = ticket.assigned_agent_id
    ticket.assigned_agent_id = assignee_id
    add_audit(
        session,
        actor=user,
        ticket=ticket,
        event_type="ticket_assigned",
        field_changed="assigned_agent_id",
        previous_value=previous,
        new_value=assignee_id,
    )
    await session.commit()
    await session.refresh(ticket)
    return ticket


async def change_status(
    session: AsyncSession,
    user: User,
    ticket: Ticket,
    new_status: str,
    reason: str | None,
) -> Ticket:
    """Apply an authorized lifecycle transition and timestamps."""
    require_ticket_access(user, ticket)
    if new_status not in TICKET_STATUSES or new_status not in TRANSITIONS.get(ticket.status, set()):
        raise HTTPException(
            status_code=status.HTTP_422_UNPROCESSABLE_ENTITY,
            detail="Invalid status transition",
        )
    roles = role_set(user)
    if "customer" in roles and not roles & {"support_agent", "support_manager", "administrator"}:
        if (
            ticket.customer_id != user.id
            or new_status != "open"
            or ticket.status not in {"resolved", "closed"}
        ):
            raise HTTPException(
                status_code=status.HTTP_403_FORBIDDEN,
                detail="Status change is not permitted",
            )
    elif "support_agent" in roles and not roles & {"support_manager", "administrator"}:
        if ticket.assigned_agent_id != user.id:
            raise HTTPException(
                status_code=status.HTTP_403_FORBIDDEN,
                detail="Status change is not permitted",
            )
    elif not roles & {"support_manager", "administrator"}:
        raise HTTPException(
            status_code=status.HTTP_403_FORBIDDEN,
            detail="Status change is not permitted",
        )
    previous = ticket.status
    ticket.status = new_status
    now = datetime.now(UTC)
    if new_status == "resolved":
        ticket.resolved_at = now
    elif new_status == "closed":
        ticket.closed_at = now
    elif new_status == "open":
        ticket.resolved_at = None
        ticket.closed_at = None
    add_audit(
        session,
        actor=user,
        ticket=ticket,
        event_type="ticket_status_changed",
        field_changed="status",
        previous_value=previous,
        new_value=new_status,
        details={"reason": reason} if reason else None,
    )
    await session.commit()
    await session.refresh(ticket)
    return ticket


async def add_message(
    session: AsyncSession,
    user: User,
    ticket: Ticket,
    body: str,
    visibility: str,
) -> TicketMessage:
    """Add a message after enforcing customer/internal-note visibility."""
    require_ticket_access(user, ticket)
    roles = role_set(user)
    if visibility == "internal" and not roles & {
        "support_agent",
        "support_manager",
        "administrator",
    }:
        raise HTTPException(
            status_code=status.HTTP_403_FORBIDDEN,
            detail="Internal notes are restricted",
        )
    if visibility == "customer_visible" and "customer" in roles and ticket.customer_id != user.id:
        raise HTTPException(
            status_code=status.HTTP_403_FORBIDDEN,
            detail="Message is not permitted",
        )
    message = TicketMessage(
        ticket_id=ticket.id,
        author_id=user.id,
        body=body.strip(),
        visibility=visibility,
    )
    session.add(message)
    await session.flush()
    add_audit(
        session,
        actor=user,
        ticket=ticket,
        event_type="ticket_message_added",
        details={"visibility": visibility},
    )
    await session.commit()
    await session.refresh(message)
    return message


async def list_audit_events(
    session: AsyncSession,
    user: User,
    ticket: Ticket,
) -> list[TicketAudit]:
    """Return read-only audit records to an owner or authorized staff user."""
    require_ticket_access(user, ticket)
    query = select(TicketAudit).where(TicketAudit.ticket_id == ticket.id)
    if not is_staff(user):
        query = query.where(TicketAudit.event_type != "ticket_message_added")
    return list((await session.scalars(query.order_by(TicketAudit.created_at))).all())
