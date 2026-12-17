"""Ticket, conversation, assignment, and audit API routes."""

from typing import Literal

from fastapi import APIRouter, Depends, HTTPException, Query, status
from sqlalchemy import select
from sqlalchemy.ext.asyncio import AsyncSession

from ..core.database import get_db_session
from ..models import Ticket, User
from ..schemas.tickets import (
    TicketAssignRequest,
    TicketAuditResponse,
    TicketCreateRequest,
    TicketListResponse,
    TicketMessageRequest,
    TicketMessageResponse,
    TicketResponse,
    TicketStatusRequest,
    TicketUpdateRequest,
)
from ..services.tickets import (
    add_message,
    assign_ticket,
    change_status,
    create_ticket,
    get_ticket_messages,
    list_audit_events,
    list_tickets,
    load_ticket,
    require_ticket_access,
    update_ticket,
)
from .deps import get_current_user

router = APIRouter(prefix="/tickets", tags=["tickets"])


def ticket_response(ticket: Ticket, messages: list | None = None) -> TicketResponse:
    """Convert a ticket and its already-authorized messages to a response."""
    return TicketResponse(
        id=ticket.id,
        ticket_number=ticket.ticket_number,
        customer_id=ticket.customer_id,
        assigned_agent_id=ticket.assigned_agent_id,
        subject=ticket.subject,
        description=ticket.description,
        category=ticket.category,
        priority=ticket.priority,
        status=ticket.status,
        sentiment=ticket.sentiment,
        created_at=ticket.created_at,
        updated_at=ticket.updated_at,
        resolved_at=ticket.resolved_at,
        closed_at=ticket.closed_at,
        messages=[TicketMessageResponse.model_validate(message) for message in messages or []],
    )


@router.post("", response_model=TicketResponse, status_code=status.HTTP_201_CREATED)
async def create(
    request: TicketCreateRequest,
    user: User = Depends(get_current_user),
    session: AsyncSession = Depends(get_db_session),
) -> TicketResponse:
    """Create a ticket for the authenticated user."""
    ticket = await create_ticket(session, user, request.subject, request.description)
    return ticket_response(ticket)


@router.get("", response_model=TicketListResponse)
async def list_(
    status_filter: Literal["open", "in_progress", "waiting_for_customer", "resolved", "closed"]
    | None = Query(default=None, alias="status"),
    priority: Literal["low", "medium", "high", "critical"] | None = None,
    category: str | None = Query(default=None, max_length=80),
    assigned_to_me: bool = False,
    assigned_agent_id: str | None = None,
    customer_id: str | None = None,
    search: str | None = Query(default=None, max_length=200),
    page: int = Query(default=1, ge=1),
    page_size: int = Query(default=20, ge=1, le=100),
    sort_by: Literal["created_at", "updated_at", "priority", "ticket_number"] = "created_at",
    sort_order: Literal["asc", "desc"] = "desc",
    user: User = Depends(get_current_user),
    session: AsyncSession = Depends(get_db_session),
) -> TicketListResponse:
    """List tickets within the authenticated user's resource scope."""
    tickets, total = await list_tickets(
        session,
        user,
        status_filter=status_filter,
        priority=priority,
        category=category,
        assigned_to_me=assigned_to_me,
        assigned_agent_id=assigned_agent_id,
        customer_id=customer_id,
        search=search,
        page=page,
        page_size=page_size,
        sort_by=sort_by,
        sort_order=sort_order,
    )
    return TicketListResponse(
        items=[ticket_response(ticket) for ticket in tickets],
        total=total,
        page=page,
        page_size=page_size,
    )


@router.get("/number/{ticket_number}", response_model=TicketResponse)
async def get_by_number(
    ticket_number: int,
    user: User = Depends(get_current_user),
    session: AsyncSession = Depends(get_db_session),
) -> TicketResponse:
    """Retrieve a ticket by its human-readable number."""
    ticket = await session.scalar(select(Ticket).where(Ticket.ticket_number == ticket_number))
    if ticket is None:
        raise HTTPException(status_code=status.HTTP_404_NOT_FOUND, detail="Ticket not found")
    require_ticket_access(user, ticket)
    messages = await get_ticket_messages(session, user, ticket)
    return ticket_response(ticket, messages)


@router.get("/{ticket_id}", response_model=TicketResponse)
async def get_detail(
    ticket_id: str,
    user: User = Depends(get_current_user),
    session: AsyncSession = Depends(get_db_session),
) -> TicketResponse:
    """Retrieve authorized ticket details and visible conversation history."""
    ticket = await load_ticket(session, ticket_id)
    messages = await get_ticket_messages(session, user, ticket)
    return ticket_response(ticket, messages)


@router.patch("/{ticket_id}", response_model=TicketResponse)
async def update(
    ticket_id: str,
    request: TicketUpdateRequest,
    user: User = Depends(get_current_user),
    session: AsyncSession = Depends(get_db_session),
) -> TicketResponse:
    """Update fields allowed by the caller's role."""
    ticket = await load_ticket(session, ticket_id)
    ticket = await update_ticket(
        session,
        user,
        ticket,
        subject=request.subject,
        description=request.description,
        category=request.category,
        priority=request.priority,
    )
    return ticket_response(ticket, await get_ticket_messages(session, user, ticket))


@router.post("/{ticket_id}/assign", response_model=TicketResponse)
async def assign(
    ticket_id: str,
    request: TicketAssignRequest,
    user: User = Depends(get_current_user),
    session: AsyncSession = Depends(get_db_session),
) -> TicketResponse:
    """Assign or unassign a ticket through the manager workflow."""
    ticket = await load_ticket(session, ticket_id)
    ticket = await assign_ticket(session, user, ticket, request.assignee_id)
    return ticket_response(ticket, await get_ticket_messages(session, user, ticket))


@router.post("/{ticket_id}/status", response_model=TicketResponse)
async def status_change(
    ticket_id: str,
    request: TicketStatusRequest,
    user: User = Depends(get_current_user),
    session: AsyncSession = Depends(get_db_session),
) -> TicketResponse:
    """Apply an authorized ticket status transition."""
    ticket = await load_ticket(session, ticket_id)
    ticket = await change_status(session, user, ticket, request.status, request.reason)
    return ticket_response(ticket, await get_ticket_messages(session, user, ticket))


@router.get("/{ticket_id}/messages", response_model=list[TicketMessageResponse])
async def messages(
    ticket_id: str,
    user: User = Depends(get_current_user),
    session: AsyncSession = Depends(get_db_session),
) -> list[TicketMessageResponse]:
    """List messages visible to the authenticated user."""
    ticket = await load_ticket(session, ticket_id)
    return [
        TicketMessageResponse.model_validate(message)
        for message in await get_ticket_messages(session, user, ticket)
    ]


@router.post("/{ticket_id}/messages", response_model=TicketMessageResponse, status_code=201)
async def add_ticket_message(
    ticket_id: str,
    request: TicketMessageRequest,
    user: User = Depends(get_current_user),
    session: AsyncSession = Depends(get_db_session),
) -> TicketMessageResponse:
    """Add a customer-visible message or authorized internal note."""
    ticket = await load_ticket(session, ticket_id)
    message = await add_message(session, user, ticket, request.body, request.visibility)
    return TicketMessageResponse.model_validate(message)


@router.get("/{ticket_id}/audit", response_model=list[TicketAuditResponse])
async def audit(
    ticket_id: str,
    user: User = Depends(get_current_user),
    session: AsyncSession = Depends(get_db_session),
) -> list[TicketAuditResponse]:
    """Return read-only audit history for an authorized ticket."""
    ticket = await load_ticket(session, ticket_id)
    return [
        TicketAuditResponse.model_validate(event)
        for event in await list_audit_events(session, user, ticket)
    ]
