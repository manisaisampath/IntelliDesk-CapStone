"""Approval-gated assignment business logic."""

from __future__ import annotations

from datetime import UTC, datetime

from fastapi import HTTPException, status
from sqlalchemy import select
from sqlalchemy.ext.asyncio import AsyncSession
from sqlalchemy.orm import selectinload

from ..models import AssignmentApproval, Ticket, User
from .auth import user_role_names
from .tickets import add_audit, can_view_ticket, load_ticket


def _roles(user: User) -> set[str]:
    return set(user_role_names(user))


def require_proposal_role(user: User) -> None:
    if not _roles(user) & {"support_agent", "support_manager", "administrator"}:
        raise HTTPException(status.HTTP_403_FORBIDDEN, "Assignment proposals are restricted")


def require_review_role(user: User) -> None:
    if not _roles(user) & {"support_manager", "administrator"}:
        raise HTTPException(status.HTTP_403_FORBIDDEN, "Approval review is restricted")


async def create_assignment_approval(
    session: AsyncSession,
    user: User,
    *,
    ticket_id: str,
    proposed_assignee_id: str,
    reason: str,
) -> AssignmentApproval:
    require_proposal_role(user)
    ticket = await load_ticket(session, ticket_id)
    if not can_view_ticket(user, ticket):
        raise HTTPException(status.HTTP_404_NOT_FOUND, "Ticket not found")

    assignee = await session.scalar(
        select(User).options(selectinload(User.roles)).where(User.id == proposed_assignee_id)
    )
    if (
        assignee is None
        or not assignee.is_active
        or "support_agent" not in set(user_role_names(assignee))
    ):
        raise HTTPException(status.HTTP_422_UNPROCESSABLE_ENTITY, "Invalid support agent")

    approval = AssignmentApproval(
        ticket_id=ticket.id,
        proposer_id=user.id,
        current_assignee_id=ticket.assigned_agent_id,
        proposed_assignee_id=proposed_assignee_id,
        reason=reason,
        status="pending",
    )
    session.add(approval)
    await session.flush()
    add_audit(
        session,
        actor=user,
        ticket=ticket,
        event_type="assignment_change_proposed",
        details={"approval_id": approval.id, "proposed_assignee_id": proposed_assignee_id},
    )
    await session.commit()
    await session.refresh(approval)
    return approval


async def _load_visible_approval(
    session: AsyncSession,
    user: User,
    approval_id: str,
) -> AssignmentApproval:
    approval = await session.scalar(
        select(AssignmentApproval).where(AssignmentApproval.id == approval_id)
    )
    if approval is None:
        raise HTTPException(status.HTTP_404_NOT_FOUND, "Approval not found")
    roles = _roles(user)
    if roles & {"support_manager", "administrator"}:
        return approval
    if "support_agent" in roles and approval.proposer_id == user.id:
        return approval
    raise HTTPException(status.HTTP_404_NOT_FOUND, "Approval not found")


async def list_assignment_approvals(
    session: AsyncSession,
    user: User,
) -> list[AssignmentApproval]:
    roles = _roles(user)
    if roles & {"support_manager", "administrator"}:
        query = select(AssignmentApproval).order_by(AssignmentApproval.created_at.desc())
    elif "support_agent" in roles:
        query = (
            select(AssignmentApproval)
            .where(AssignmentApproval.proposer_id == user.id)
            .order_by(AssignmentApproval.created_at.desc())
        )
    else:
        raise HTTPException(status.HTTP_403_FORBIDDEN, "Approval list is restricted")
    return list((await session.scalars(query)).all())


async def get_assignment_approval(
    session: AsyncSession,
    user: User,
    approval_id: str,
) -> AssignmentApproval:
    return await _load_visible_approval(session, user, approval_id)


async def review_assignment_approval(
    session: AsyncSession,
    user: User,
    approval_id: str,
    *,
    approved: bool,
    comment: str | None,
) -> AssignmentApproval:
    require_review_role(user)
    approval = await _load_visible_approval(session, user, approval_id)

    if approval.status != "pending":
        return approval
    if approval.proposer_id == user.id:
        raise HTTPException(status.HTTP_409_CONFLICT, "The proposer cannot review this request")

    now = datetime.now(UTC)
    approval.reviewer_id = user.id
    approval.review_comment = comment
    approval.reviewed_at = now

    ticket = await session.scalar(select(Ticket).where(Ticket.id == approval.ticket_id))
    if ticket is None:
        raise HTTPException(status.HTTP_404_NOT_FOUND, "Ticket not found")

    if approved:
        assignee = await session.scalar(
            select(User)
            .options(selectinload(User.roles))
            .where(User.id == approval.proposed_assignee_id)
        )
        if (
            assignee is None
            or not assignee.is_active
            or "support_agent" not in set(user_role_names(assignee))
        ):
            approval.status = "rejected"
            approval.execution_result = "Rejected: proposed assignee is no longer valid"
            add_audit(
                session,
                actor=user,
                ticket=ticket,
                event_type="assignment_change_rejected",
                details={"approval_id": approval.id, "reason": approval.execution_result},
            )
            await session.commit()
            await session.refresh(approval)
            return approval

        previous = ticket.assigned_agent_id
        ticket.assigned_agent_id = assignee.id
        approval.status = "approved"
        approval.execution_result = "Assignment updated successfully"
        add_audit(
            session,
            actor=user,
            ticket=ticket,
            event_type="assignment_change_approved",
            field_changed="assigned_agent_id",
            previous_value=previous,
            new_value=assignee.id,
            details={"approval_id": approval.id},
        )
    else:
        approval.status = "rejected"
        approval.execution_result = "Assignment proposal rejected"
        add_audit(
            session,
            actor=user,
            ticket=ticket,
            event_type="assignment_change_rejected",
            details={"approval_id": approval.id},
        )

    await session.commit()
    await session.refresh(approval)
    return approval
